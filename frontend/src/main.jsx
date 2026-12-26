import React from "react";
import { createRoot } from "react-dom/client";
import { QueryClientProvider } from "@tanstack/react-query";
import { qc } from "./lib/queryClient";
import App from "./App";
import "./style.css";

createRoot(document.getElementById("root")).render(
    <QueryClientProvider client={qc}>
        <App />
    </QueryClientProvider>,
);
