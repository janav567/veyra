import { useCallback, useEffect, useState } from "react";
import { fetchHealth } from "../services/api";

export function useHealth() {
  const [state, setState] = useState({
    status: "loading", // "loading" | "connected" | "error"
    data: null,
    error: null,
  });

  const checkHealth = useCallback(async (signal) => {
    setState({ status: "loading", data: null, error: null });

    try {
      const data = await fetchHealth(signal);
      if (signal?.aborted) return;

      if (data?.status === "ok") {
        setState({ status: "connected", data, error: null });
      } else {
        setState({
          status: "error",
          data,
          error: "Unexpected health response from backend.",
        });
      }
    } catch (err) {
      if (signal?.aborted || err.name === "AbortError") return;
      setState({
        status: "error",
        data: null,
        error: err.message || "Unable to reach backend API.",
      });
    }
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    checkHealth(controller.signal);
    return () => controller.abort();
  }, [checkHealth]);

  return { ...state, refresh: () => checkHealth() };
}
