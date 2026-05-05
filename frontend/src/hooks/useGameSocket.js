import { useEffect, useRef, useCallback } from 'react';
import { WS_URL } from '../utils/constants';

/**
 * Custom hook for WebSocket connection with exponential backoff reconnection.
 * Dispatches all server messages directly to the game reducer.
 */
export function useGameSocket(roomCode, playerId, dispatch) {
  const wsRef = useRef(null);
  const reconnectAttempt = useRef(0);
  const maxReconnectAttempts = 10;
  const intentionalClose = useRef(false);

  const connect = useCallback(() => {
    if (!roomCode || !playerId) return;

    const url = `${WS_URL}/ws/game/${roomCode}/?player_id=${playerId}`;
    const ws = new WebSocket(url);
    wsRef.current = ws;

    ws.onopen = () => {
      reconnectAttempt.current = 0;
    };

    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        dispatch(data);
      } catch (e) {
        console.error('Failed to parse WS message:', e);
      }
    };

    ws.onclose = () => {
      if (intentionalClose.current) return;

      // Exponential backoff reconnection
      if (reconnectAttempt.current < maxReconnectAttempts) {
        const delay = Math.min(1000 * Math.pow(2, reconnectAttempt.current), 30000);
        reconnectAttempt.current += 1;
        setTimeout(connect, delay);
      }
    };

    ws.onerror = () => {
      ws.close();
    };
  }, [roomCode, playerId, dispatch]);

  useEffect(() => {
    intentionalClose.current = false;
    connect();

    return () => {
      intentionalClose.current = true;
      if (wsRef.current) {
        wsRef.current.close();
      }
    };
  }, [connect]);

  const sendMessage = useCallback((data) => {
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify(data));
    }
  }, []);

  return { sendMessage };
}
