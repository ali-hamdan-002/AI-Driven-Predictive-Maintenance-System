# signals.py
import logging
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth import get_user_model
from .models import Filter, Maintenance,Routine, ModelMaintenance
from .notifications import send_notification, send_notification_to_role

logger = logging.getLogger(__name__)
User = get_user_model()

@receiver(post_save, sender=Filter)
def filter_created(sender, instance, created, **kwargs):
    """
    Signal when a new Filter is created - notify superuser
    """
    if created:
        logger.info(f"New filter created: {instance.id}")
        
        # Send notification to all superusers
        superusers = User.objects.filter(is_superuser=True)
        for superuser in superusers:
            send_notification(
                superuser,
                "New Filter Created",
                f"A new filter (ID: {instance.id}) has been created.",
                {"type": "filter_created", "filter_id": str(instance.id)}
            )

@receiver(post_save, sender=Maintenance)
def maintenance_created(sender, instance, created, **kwargs):
    """
    Signal when a new Maintenance is created - notify receptionists
    """
    if created:
        logger.info(f"New maintenance created: {instance.id}")
        
        # Send notification to all receptionists
        send_notification_to_role(
            User.Role.RECEPTIONIST,
            "New Maintenance Request",
            f"A new maintenance request (ID: {instance.id}) has been created.",
            {"type": "maintenance_created", "maintenance_id": str(instance.id)}
        )

@receiver(post_save, sender=Maintenance)
def maintenance_user_assigned(sender, instance, **kwargs):
    """
    Signal when a user is assigned to Maintenance - notify client and maintenance worker
    """
    # Check if user was just assigned (user field was updated and is not None)
    if instance.user_id and instance.filter:
        logger.info(f"User {instance.user_id} assigned to maintenance {instance.id}")
        
        # Get the filter owner (client)
        client = instance.filter.user
        
        # Notification for maintenance worker
        send_notification(
            instance.user,
            "New Maintenance Assignment",
            f"You have been assigned to maintenance at location: {instance.filter.location}",
            {
                "type": "maintenance_assignment", 
                "maintenance_id": str(instance.id),
                "filter_id": str(instance.filter.id),
                "location": str(instance.filter.location)
            }
        )
        
        # Notification for client
        send_notification(
            client,
            "Maintenance Worker Assigned",
            "A maintenance worker has been assigned to your filter. You don't need to worry.",
            {
                "type": "maintenance_worker_assigned", 
                "maintenance_id": str(instance.id),
                "filter_id": str(instance.filter.id)
            }
        )


# @receiver(post_save, sender=Routine)
# def routine_created(sender, instance, created, **kwargs):
#     """
#     Signal when a new Routine is created
#     """
#     if created:
#         logger.info(f"New Routine created: ID {instance.id} for Filter {instance.filter.id}")
#         # Empty signal as requested - you can add functionality here later
#         pass

@receiver(post_save, sender=ModelMaintenance)
def model_maintenance_created_or_updated(sender, instance, created, **kwargs):
    """
    Signal when a ModelMaintenance is created or updated
    Send notification to the user who owns the filter
    """
    # Get the filter owner (user)
    filter_owner = instance.filter.user
    
    # Prepare notification content based on whether it was created or updated
    if created:
        title = "New Maintenance Prediction"
        body = f"New maintenance predicted for {instance.component_type}"
        action = "created"
    else:
        title = "Maintenance Prediction Updated"
        body = f"Maintenance prediction for {instance.component_type} was updated"
        action = "updated"
    
    # Prepare data payload
    data = {
        "type": "model_maintenance_" + action,
        "model": "ModelMaintenance",
        "id": str(instance.id),
        "filter_id": str(instance.filter.id),
        "component_type": instance.component_type,
    }
    
    # Send notification to the filter owner
    logger.info(f"Sending notification for ModelMaintenance {instance.id} to user {filter_owner.id}")
    send_notification(filter_owner, title, body, data)
    
    ##############################################################################################################

import logging
from django.conf import settings
from django.db import transaction
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone
from sklearn.preprocessing import MinMaxScaler

import numpy as np
import joblib
import tensorflow as tf
from ml_models.model_loader import model as ML_MODEL
import os
from .models import (
    Routine,
    Maintenance,
    ModelMaintenance,
    Filter,
    Error,
)
    
# MODEL_PATH = getattr(settings, "ML_MODEL_PATH",
#                      r"C:/Projects/PROJECT2/kirby/src/ml_models/final_bidirectional_pdm_model.keras")
SCALER_PATH = getattr(settings, "ML_SCALER_PATH", None)
SCALER = None

if os.path.exists(SCALER_PATH):
    try:
        SCALER = joblib.load(SCALER_PATH)
        logger.info("Loaded target scaler from %s", SCALER_PATH)
    except Exception as exc:
        SCALER = None
        logger.exception("Failed to load target scaler: %s", exc)
else:
    logger.warning("Target scaler not found at %s", SCALER_PATH)
    
    
WINDOW_SIZE = 168
FEATURE_COLS = [
    'voltage', 'flow_rate', 'water_pressure', 'filter_vibration',
    'error1', 'error2', 'error3', 'error4', 'error5',
    'age', 'year', 'month', 'day', 'hour', 'model_encoded'
]

field_mapping = {
    'voltage': 'volt',              # adjust if your field name is 'volt'
    'flow_rate': 'flow_rate',       # change if different
    'water_pressure': 'pressure',   # adjust to your field name
    'filter_vibration': 'vibration',
    # errors assumed to be boolean/0-1 fields on Routine (if not, see notes below)
    'error1': 'error1',
    'error2': 'error2',
    'error3': 'error3',
    'error4': 'error4',
    'error5': 'error5',
    'age': lambda r: getattr(r.filter, 'age', 0),
    'year': lambda r: r.timestamp.year,
    'month': lambda r: r.timestamp.month,
    'day': lambda r: r.timestamp.day,
    'hour': lambda r: r.timestamp.hour,
    'model_encoded': lambda r: model_encoding_map().get(getattr(r.filter, 'model'), 0)
}

def model_encoding_map():
    return {
        'model1': 0,
        'model2': 1,
        'model3': 2,
        'model4': 3,
    }

def build_input_for_filter(filter_obj):
    """
    Returns a numpy array shaped (1, WINDOW_SIZE, len(FEATURE_COLS))
    or None if not enough data and padding not desired.
    """
    # Query last WINDOW_SIZE Routine rows for this filter (newest first)
    qs = Routine.objects.filter(filter=filter_obj).order_by('-timestamp')[:WINDOW_SIZE]
    rows = list(qs)  # newest -> oldest

    if not rows:
        return None

    # If fewer than WINDOW_SIZE, pad by repeating the oldest available row
    if len(rows) < WINDOW_SIZE:
        logger.warning("Only %d routine rows found for filter %s; padding to %d", len(rows), filter_obj.id, WINDOW_SIZE)
        oldest = rows[-1]
        while len(rows) < WINDOW_SIZE:
            rows.append(oldest)  # pad with oldest record

    # we need chronological order oldest -> newest
    rows = list(reversed(rows[:WINDOW_SIZE]))

    features = []
    for r in rows:
        feat_row = []
        for fname in FEATURE_COLS:
            mapper = field_mapping.get(fname)
            if mapper is None:
                # try direct attribute
                val = getattr(r, fname, 0)
            elif callable(mapper):
                try:
                    val = mapper(r)
                except Exception:
                    val = 0
            else:
                val = getattr(r, mapper, 0)
            # ensure numeric scalar
            if val is None:
                val = 0
            feat_row.append(float(val))
        features.append(feat_row)

    arr = np.array(features, dtype=np.float32)  # shape (WINDOW_SIZE, n_features)
    # apply scaler if present (scaler expects 2D array rows x features)
    if SCALER is not None:
        try:
            arr = SCALER.transform(arr)
        except Exception:
            logger.exception("Scaler.transform failed; continuing without scaler")
    # reshape for model: (1, WINDOW_SIZE, n_features)
    return arr.reshape((1, WINDOW_SIZE, arr.shape[1]))


def decode_component_from_probs(probs):
    """
    Convert probability vector to ModelMaintenance.ComponentType value.
    Assumes order of classes during training corresponds to component_order below.
    """
    component_order = [
        'pre_filter',  # idx 0
        'membrane',    # idx 1
        'carbon',      # idx 2
        'uv_bulb'      # idx 3
    ]
    idx = int(np.argmax(probs))
    return component_order[idx] if 0 <= idx < len(component_order) else component_order[0]


# ----------------------------
# Signal receiver
# ----------------------------
@receiver(post_save, sender=Routine)
def routine_created(sender, instance: Routine, created, **kwargs):
    if not created:
        return

    logger.info("Routine created (id=%s) for filter %s — running ML flow", instance.id, instance.filter.id)

    if ML_MODEL is None:
        logger.error("ML model not loaded; skipping prediction.")
        return

    X = build_input_for_filter(instance.filter)
    if X is None:
        logger.warning("No input window could be built for filter %s; skipping prediction.", instance.filter.id)
        return

    try:
        # Predict. We expect a two-output model: [days_pred, component_probs]
        pred = ML_MODEL.predict(X, verbose=0)
    except Exception as exc:
        logger.exception("Model prediction failed for filter %s: %s", instance.filter.id, exc)
        return

    
    # ------- parse outputs -------
    # Common case: model was built with two outputs -> Keras returns a list [days_array, comp_probs_array]
    days_pred = None
    comp_str = None
    try:
        if isinstance(pred, list) and len(pred) >= 2:
            # days output: shape (1,1) or (1,)
            days_pred = float(np.ravel(pred[0])[0])
            comp_probs = np.ravel(pred[1])
            comp_str = decode_component_from_probs(comp_probs)
        else:
            # single-output heuristics:
            arr = np.asarray(pred)
            if arr.ndim == 2 and arr.shape[1] >= 4:
                # assume last 4 columns are component probs, first column is days
                days_pred = float(arr[0, 0])
                comp_probs = arr[0, 1:1+4]
                comp_str = decode_component_from_probs(comp_probs)
            else:
                # fallback: treat single scalar as days prediction
                days_pred = float(np.ravel(arr)[0])
                comp_str = 'pre_filter'  # fallback default
    except Exception:
        logger.exception("Failed to parse model outputs; raw prediction: %s", pred)
        # set conservative defaults
        days_pred = float(30)
        comp_str = 'pre_filter'

    logger.info("Prediction for filter %s: days=%s, component=%s", instance.filter.id, days_pred, comp_str)

    # ----------------------------
    # Persist ModelMaintenance + Maintenance in DB atomically
    # ----------------------------
    try:
        with transaction.atomic():
            mm = ModelMaintenance.objects.create(
                filter=instance.filter,
                component_type=comp_str,
                # model gives no human feedback -> set default (consider making this nullable)
                feedback=ModelMaintenance.Feedback.GOOD,
                accept=False
            )

            maintenance = Maintenance.objects.create(
                filter=instance.filter,
                component_type=comp_str,
                source=Maintenance.SourceType.MODEL,
                type=Maintenance.Type.PREDICTIVE,
                status=Maintenance.Status.IN_QUEUE,  # keep IN_QUEUE to satisfy clean()
                user=None,
                model_maintenance=mm
            )

            # Optionally: store predicted date or days somewhere, e.g. in ModelMaintenance as extra field
            # If you want to store predicted date:
            # predicted_date = timezone.now().date() + timezone.timedelta(days=int(round(days_pred)))
            # mm.predicted_date = predicted_date
            # mm.save(update_fields=['predicted_date'])
    except Exception as exc:
        logger.exception("Failed to create ModelMaintenance/Maintenance: %s", exc)
        return

    logger.info("ModelMaintenance id=%s and Maintenance id=%s created for filter %s", mm.id, maintenance.id, instance.filter.id)