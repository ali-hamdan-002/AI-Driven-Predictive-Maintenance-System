from datetime import timedelta
from bisect import bisect_right
from collections import defaultdict
from django.contrib.auth import get_user_model
from django.utils import timezone
from django.db.models import Count, Avg, F
from django.db.models.functions import TruncMonth
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from ai.models import Filter, Routine, Error, Failure, Maintenance, ModelMaintenance

User = get_user_model()

class stats1(APIView):
    def get(self, request):
        total_failures = Failure.objects.count()
        
        qs = (
            Failure.objects
            .values("component_type")
            .annotate(count=Count("id"))
        )
        
        data = []
        for entry in qs:
            comp = entry["component_type"]
            count = entry["count"]
            percentage = (count / total_failures * 100) if total_failures > 0 else 0
            data.append({
                "component_type": comp,
                "failures": count,
                "percentage": round(percentage, 2)
            })

        return Response(data, status=status.HTTP_200_OK)
    
    
class stats2(APIView):
    def get(self, request):
        total = ModelMaintenance.objects.count()
        accepted = ModelMaintenance.objects.filter(accept=True).count()

        percentage = round((accepted / total) * 100, 2) if total else 0.0
        
        data = []
        
        data.append({
            "total_model_maintenances": total,
            "accepted_model_maintenances": accepted,
            "acceptance_percentage": percentage
        })
        
        return Response(data, status=status.HTTP_200_OK)
        
        
class stats3(APIView):
    def get(self, request):
        total_errors = Error.objects.count()

        qs = (
            Error.objects
            .values("type")
            .annotate(count=Count("id"))
        )

        data = []
        for entry in qs:
            err_type = entry["type"]
            count = entry["count"]
            pct = (count / total_errors * 100) if total_errors else 0.0
            data.append({
                "type": err_type,
                "count": count,
                "percentage": round(pct, 2)
            })
            
        return Response(data, status=status.HTTP_200_OK)
    
class stats4(APIView):
    def get(self, request):
        months = int(request.query_params.get("months", 0))
        now = timezone.now()
        qs = Maintenance.objects.all()

        if months > 0:
            days = months * 30
            from_date = now - timedelta(days=days)
            qs = qs.filter(timestamp__gte=from_date)
        else:
            from_date = None

        count = qs.count()
        
        data = []
        
        data.append({
            "months": months,
            "from_date": from_date,
            "to_date": now,
            "count": count
        })
        
        return Response(data, status=status.HTTP_200_OK)
    
class stats5(APIView):
    def get(self, request):
        total_failures = Failure.objects.count()
        
        matched_failures = Failure.objects.filter(
            filter_id__in=Maintenance.objects.values_list("filter_id", flat=True),
            timestamp__in=Maintenance.objects.values_list("timestamp", flat=True)
        ).count()

        percentage = (
            (matched_failures / total_failures) * 100 if total_failures > 0 else 0
        )
        
        data = []
        
        data.append({
            "total_failures": total_failures,
            "matched_failures": matched_failures,
            "percentage": round(percentage, 2)
        })
        
        return Response(data, status=status.HTTP_200_OK)
    
class stats6(APIView):
    def get(self, request):
        component_keys = [choice[0] for choice in Failure.ComponentType.choices]
        error_keys = [choice[0] for choice in Error.ErrorType.choices]

        # 2) Load errors and group by filter_id; keep lists of (timestamp, type) sorted asc
        errors_qs = Error.objects.order_by('filter_id', 'timestamp').values_list(
            'filter_id', 'timestamp', 'type'
        )
        errors_by_filter = defaultdict(list)  # filter_id -> list of (timestamps_list, types_list)
        for filt_id, ts, etype in errors_qs:
            errors_by_filter[filt_id].append((ts, etype))

        # Convert each list into two parallel lists for binary search (timestamps, types)
        for filt_id, lst in list(errors_by_filter.items()):
            timestamps = [t for (t, _) in lst]
            types = [ty for (_, ty) in lst]
            errors_by_filter[filt_id] = (timestamps, types)

        # 3) Load failures (component_type, filter_id, timestamp)
        failures_qs = Failure.objects.order_by('filter_id', 'timestamp').values_list(
            'component_type', 'filter_id', 'timestamp'
        )

        # 4) Initialize counts matrix
        counts = {(comp, err): 0 for comp in component_keys for err in error_keys}
        totals_per_component = {comp: 0 for comp in component_keys}

        # 5) For each failure, find last error for same filter with timestamp <= failure.timestamp
        for comp_type, filt_id, f_ts in failures_qs:
            totals_per_component[comp_type] += 1

            # if there are no errors for this filter -> skip (counts remain zero)
            if filt_id not in errors_by_filter:
                continue

            timestamps, types = errors_by_filter[filt_id]
            # find insertion point to keep timestamps sorted; bisect_right gives index of first ts > f_ts
            idx = bisect_right(timestamps, f_ts) - 1
            if idx >= 0:
                matched_error_type = types[idx]
                counts[(comp_type, matched_error_type)] += 1
            else:
                # no prior error for this filter before the failure -> skip (no mapping)
                continue

        # 6) Build result matrix (exactly 20 entries), compute percentages per component
        result = []
        for comp in component_keys:
            comp_total = totals_per_component.get(comp, 0)
            for err in error_keys:
                cnt = counts.get((comp, err), 0)
                pct = round((cnt / comp_total * 100), 2) if comp_total else 0.0
                result.append({
                    'component_type': comp,
                    'error_type': err,
                    'count': cnt,
                    'percentage': pct
                })

        return Response({
            'total_failures': sum(totals_per_component.values()),
            'matrix': result,
        }, status=status.HTTP_200_OK)
        
def months_between(earlier, later):
    years = later.year - earlier.year
    months = later.month - earlier.month
    total = years * 12 + months

    if (later.day, later.hour, later.minute, later.second, later.microsecond) < (
        earlier.day, earlier.hour, earlier.minute, earlier.second, earlier.microsecond
    ):
        total -= 1
    return total

class stats7(APIView):
    def get(self, request):
        buckets = {
            "less_than_3_months": 0,
            "3_to_6_months": 0,
            "6_to_9_months": 0,
            "9_to_12_months": 0,
            "more_than_12_months": 0,
        }

        qs = Maintenance.objects.filter(type=Maintenance.Type.PREDICTIVE).order_by('filter_id', 'timestamp').values_list(
            'filter_id', 'timestamp'
        )

        prev_ts_by_filter = {}

        for filt_id, ts in qs:
            prev = prev_ts_by_filter.get(filt_id)
            if prev is not None:
                months = months_between(prev, ts)
                if months < 3:
                    buckets["less_than_3_months"] += 1
                elif months < 6:
                    buckets["3_to_6_months"] += 1
                elif months < 9:
                    buckets["6_to_9_months"] += 1
                elif months <= 12:
                    buckets["9_to_12_months"] += 1
                else:
                    buckets["more_than_12_months"] += 1

            prev_ts_by_filter[filt_id] = ts

        total_intervals = sum(buckets.values())
        buckets["total_intervals"] = total_intervals

        return Response(buckets, status=status.HTTP_200_OK)
    
class stats8(APIView):
    def get(self, request):
        feedback_counts = (
            ModelMaintenance.objects
            .values("feedback")
            .annotate(count=Count("id"))
        )
        
        counts = {fb["feedback"]: fb["count"] for fb in feedback_counts}
        
        all_choices = dict(ModelMaintenance.Feedback.choices).keys()
        for choice in all_choices:
            counts.setdefault(choice, 0)
            
        total = sum(counts.values())
        
        percentages = {
            k: round((v / total) * 100, 2) if total > 0 else 0.0
            for k, v in counts.items()
        }
        
        data = []
        
        data.append({
            "total": total,
            "counts": counts,
            "percentages": percentages,
        })
        
        return Response(data, status=status.HTTP_200_OK)
    
class stats9(APIView):
    def get(self, request):
        qs = (
            User.objects.filter(role=User.Role.CLIENT)
            .annotate(month=TruncMonth("date_joined"))
            .values("month")
            .annotate(count=Count("id"))
            .order_by("month")
        )

        results = {entry["month"].strftime("%Y-%m"): entry["count"] for entry in qs}

        return Response(results, status=status.HTTP_200_OK)
    
class stats10(APIView):
    def get(self, request):
        TIME_DELTA = timedelta(minutes=0)
        
        routines = Routine.objects.select_related('filter').all()
        
        stats = defaultdict(lambda: {'volt': [], 'rotate': [], 'pressure': [], 'vibration': []})
        
        for error in Error.objects.select_related('filter').all():
            matched_routines = [
                r for r in routines
                if r.filter_id == error.filter_id
                and abs((r.timestamp - error.timestamp).total_seconds()) <= TIME_DELTA.total_seconds()
            ]
            for r in matched_routines:
                stats[error.type]['volt'].append(r.volt)
                stats[error.type]['rotate'].append(r.rotate)
                stats[error.type]['pressure'].append(r.pressure)
                stats[error.type]['vibration'].append(r.vibration)
                
        results = []
        for error_type, measures in stats.items():
            for measure_name in ['volt', 'rotate', 'pressure', 'vibration']:
                values = measures[measure_name]
                avg_value = sum(values) / len(values) if values else None
                results.append({
                    'error_type': error_type,
                    'measure': measure_name,
                    'average': avg_value
                })
                
        return Response(results, status=status.HTTP_200_OK)
    
class stats11(APIView):
    def get(self, request):
        qs = Error.objects.order_by('timestamp').all()
        
        data = defaultdict(lambda: defaultdict(int))
        
        for error in qs:
            year_month = error.timestamp.strftime("%Y-%m")
            type = error.type
            data[year_month][type] += 1

        return Response(data, status=status.HTTP_200_OK)
    
class stats12(APIView):
    def get(self, request):
        qs = Failure.objects.order_by('timestamp').all()
        
        data = defaultdict(lambda: defaultdict(int))
        
        for failure in qs:
            year_month = failure.timestamp.strftime("%Y-%m")
            component_type = failure.component_type
            data[year_month][component_type] += 1

        return Response(data, status=status.HTTP_200_OK)
    
class stats13(APIView):
    def get(self, request):
        qs = ModelMaintenance.objects.order_by('timestamp').all()
        
        data = defaultdict(int)
        
        for model_maintenance in qs:
            year_month = model_maintenance.timestamp.strftime("%Y-%m")
            data[year_month] += 1

        return Response(data, status=status.HTTP_200_OK)