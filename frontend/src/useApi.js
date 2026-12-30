import { useCallback, useEffect, useState } from "react";
import api, { errorText } from "./api";

// Loads data from the backend and gives the page { data, error, reload }
export default function useApi(url) {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [version, setVersion] = useState(0);

  useEffect(() => {
    let active = true;
    api
      .get(url)
      .then((response) => {
        if (!active) return;
        setData(response.data);
        setError("");
      })
      .catch((err) => active && setError(errorText(err)));
    return () => {
      active = false;
    };
  }, [url, version]);

  const reload = useCallback(() => setVersion((v) => v + 1), []);
  return { data, error, reload };
}