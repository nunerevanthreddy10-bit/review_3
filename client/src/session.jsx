import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api } from "./api.js";

const SessionContext = createContext(null);
export const useSession = () => useContext(SessionContext);

export function SessionProvider({ children }) {
  // undefined = still checking, null = signed out
  const [user, setUser] = useState(undefined);
  const [error, setError] = useState("");

  const check = useCallback(() => {
    setError("");
    api("/account/me")
      .then((data) => setUser(data.user))
      .catch((err) => (err.status === 401 ? setUser(null) : setError(err.message)));
  }, []);

  useEffect(() => {
    check();
    const out = () => setUser(null);
    window.addEventListener("signed-out", out);
    return () => window.removeEventListener("signed-out", out);
  }, [check]);

  const logout = async () => {
    await api("/account/logout", { method: "POST" });
    setUser(null);
  };
  return <SessionContext value={{ user, setUser, logout, error, check }}>{children}</SessionContext>;
}
