import React from "react";
import ReactDOM from "react-dom/client";
import App from "./App";
import "./styles/globals.css";

/**
 * 프론트엔드 진입점.
 *
 * React 18 createRoot로 #root에 App을 마운트한다.
 * 라우터/QueryClient/i18n Provider는 phase 03(인증) 이후에 추가한다.
 */
// OAuth 세션 쿠키는 Caddy 앞단(http://localhost) 오리진에만 저장되므로,
// Vite dev 서버(5173)로 직접 접속하면 로그인 후에도 인증이 유지되지 않는다.
// 로컬 개발 편의를 위해 5173 접속을 Caddy 오리진으로 자동 리다이렉트한다.
if (
  typeof window !== "undefined" &&
  window.location.host === "localhost:5173"
) {
  const target = `http://localhost${window.location.pathname}${window.location.search}${window.location.hash}`;
  window.location.replace(target);
}

const container = document.getElementById("root");
if (!container) {
  throw new Error("root container not found");
}

ReactDOM.createRoot(container).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
);
