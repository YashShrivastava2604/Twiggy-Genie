import { useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { useAuth } from "../store/auth";
import { useChat } from "../features/chat/useChat";
import { useCommerce } from "../features/commerce/useCommerce";
import Sidebar from "../components/layout/Sidebar";
import ChatPanel from "../features/chat/ChatPanel";
import CartPanel from "../features/commerce/CartPanel";
import Auth from "../features/auth/Auth";
import Preferences from "../components/preferences/Preferences";
export default function Workspace({ token, profile }) {
  const chat = useChat(token);
  const commerce = useCommerce(token, profile);
  const [modal, setModal] = useState("");
  const [side, setSide] = useState(false);
  const q = useQueryClient();
  const setToken = useAuth((s) => s.setToken);
  const signOut = () => {
    q.clear();
    setToken("");
  };
  return (
    <div className="workspace grid h-[100dvh] grid-cols-[245px_minmax(0,1fr)_320px] max-[1050px]:grid-cols-[200px_minmax(0,1fr)_270px] max-[800px]:grid-cols-[minmax(0,1fr)_240px] max-[600px]:flex max-[600px]:h-auto max-[600px]:flex-col">
      <Sidebar {...chat} {...{ side, setSide, setModal, profile, signOut }} />
      <ChatPanel
        {...{ chat, profile, side, setSide, setModal }}
        {...commerce}
      />
      <CartPanel
        {...commerce}
        {...{ profile, setModal }}
        busy={chat.busy}
        send={chat.send}
      />
      {modal && (
        <div
          className="overlay fixed inset-0 z-50 grid min-h-[100dvh] place-items-center overflow-auto bg-black/40 p-5"
          role="dialog"
          aria-modal="true"
          aria-label={modal === "eval" ? "Evaluation session" : "Preferences"}
        >
          {modal === "eval" ? (
            <Auth evaluation onClose={() => setModal("")} />
          ) : (
            <Preferences
              {...{ profile, token }}
              close={() => {
                setModal("");
                chat.invalidateApproval();
                chat.setNotice("Review a fresh preview before confirming.");
              }}
            />
          )}
        </div>
      )}
    </div>
  );
}
