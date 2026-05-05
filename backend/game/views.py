import json
import uuid

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST, require_GET

from . import redis_manager as rm


@csrf_exempt
@require_POST
def room_create(request):
    """POST /api/rooms/create/ — Create a new room."""
    try:
        body = json.loads(request.body)
    except (json.JSONDecodeError, ValueError):
        return JsonResponse({'error': 'Invalid JSON.'}, status=400)

    player_name = body.get('player_name', '').strip()
    if not player_name or len(player_name) > 12:
        return JsonResponse({'error': 'Name must be 1-12 characters.'}, status=400)

    total_rounds = body.get('total_rounds', 5)
    try:
        total_rounds = int(total_rounds)
        total_rounds = max(1, min(total_rounds, 10))
    except (TypeError, ValueError):
        total_rounds = 5

    player_id = str(uuid.uuid4())
    code = rm.create_room(host_id=player_id, host_name=player_name, total_rounds=total_rounds)

    return JsonResponse({
        'code': code,
        'player_id': player_id,
        'player_name': player_name,
        'total_rounds': total_rounds,
    })


@csrf_exempt
@require_POST
def room_join(request):
    """POST /api/rooms/join/ — Join an existing room."""
    try:
        body = json.loads(request.body)
    except (json.JSONDecodeError, ValueError):
        return JsonResponse({'error': 'Invalid JSON.'}, status=400)

    code = body.get('code', '').strip().upper()
    player_name = body.get('player_name', '').strip()

    if not code or len(code) != 6:
        return JsonResponse({'error': 'Invalid room code.'}, status=400)

    if not player_name or len(player_name) > 12:
        return JsonResponse({'error': 'Name must be 1-12 characters.'}, status=400)

    player_id = str(uuid.uuid4())
    result = rm.join_room(code, player_id, player_name)

    if result is None:
        return JsonResponse({'error': 'Room not found.'}, status=404)

    if 'error' in result:
        return JsonResponse(result, status=400)

    return JsonResponse({
        'code': code,
        'player_id': player_id,
        'player_name': player_name,
        'room_state': result,
    })


@require_GET
def room_status(request, code: str):
    """GET /api/rooms/{code}/status/ — Get room state for reconnection."""
    code = code.upper()
    state = rm.get_room_state(code)

    if state is None:
        return JsonResponse({'error': 'Room not found.'}, status=404)

    return JsonResponse({'code': code, 'room_state': state})
