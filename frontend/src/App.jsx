import { useQuery } from "@tanstack/react-query";
import { LoaderCircle } from "lucide-react";
import { useAuth } from "./store/auth";
import { api } from "./api";
import Auth from "./features/auth/Auth";
import Workspace from "./pages/Workspace";
export default function App() {
  const token = useAuth((s) => s.token),
    setToken = useAuth((s) => s.setToken);
  const profile = useQuery({
    queryKey: ["profile", token],
    queryFn: () => api("/api/auth/me", token),
    enabled: !!token,
  });
  if (!token)
    return (
      <div className="auth-page grid min-h-[100dvh] place-items-center p-5">
        <Auth />
      </div>
    );
  if (profile.isError)
    return (
      <div className="auth-page grid min-h-[100dvh] place-items-center p-5">
        <div className="auth-card">
          <h2>Unable to load session</h2>
          <p>{profile.error.message}</p>
          <button onClick={() => profile.refetch()}>Retry</button>
          <button onClick={() => setToken("")}>Sign out</button>
        </div>
      </div>
    );
  if (!profile.data)
    return (
      <div className="auth-page grid min-h-[100dvh] place-items-center p-5">
        <LoaderCircle className="spin animate-spin" />
      </div>
    );
  return <Workspace key={token} token={token} profile={profile.data} />;
}
