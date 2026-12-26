import { create } from "zustand";
export const useAuth = create((set) => ({
  token: sessionStorage.getItem("twiggy-token") || "",
  setToken: (token) => {
    if (token) sessionStorage.setItem("twiggy-token", token);
    else sessionStorage.removeItem("twiggy-token");
    set({ token });
  },
}));
