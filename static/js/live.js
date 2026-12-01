// Áreas ao vivo: atualizam partes da página sem recarregá-la.
//
// Estrutura HTML:
//   <div data-live-url="/matches/<id>/live/" data-live-interval="10"
//        data-live-ws="/ws/matches/<id>/">            (WebSocket opcional)
//   ... <div data-live-region="score">...</div> (em qualquer ponto da página)
//
// O endpoint responde com JSON: {version, interval, regions: {name: html}}.
// O servidor define "interval" em segundos: a página atualiza mais rápido
// quando a partida começa e para quando ela termina (intervalo 0).
//
// Se o WebSocket estiver disponível, qualquer mensagem dispara uma atualização
// imediata. A consulta periódica continua como garantia; sem WebSocket
// (por exemplo, se o consumer não estiver publicado), a página só consulta o endpoint.
(function () {
  "use strict";

  const MAX_BACKOFF = 60000;
  const WS_POLL_INTERVAL = 60000;
  const WS_MAX_ATTEMPTS = 3;

  document.querySelectorAll("[data-live-url]").forEach(setUp);

  function setUp(root) {
    const url = root.dataset.liveUrl;
    let interval = Number(root.dataset.liveInterval || 0) * 1000;
    let version = null;
    let timer = null;
    let failures = 0;
    let socket = null;
    let socketOpen = false;

    function schedule(ms) {
      clearTimeout(timer);
      if (ms > 0) timer = setTimeout(refresh, ms);
    }

    // Não substitua uma área com a qual a pessoa esteja interagindo (campo
    // em foco ou formulário de cancelamento aberto); tente no próximo ciclo.
    function isBusy(region) {
      return (
        region.contains(document.activeElement) ||
        region.querySelector(".collapse.show, .collapsing") !== null
      );
    }

    function apply(data) {
      if (data.version === version) return;
      let complete = true;
      Object.entries(data.regions || {}).forEach(function ([name, html]) {
        document
          .querySelectorAll('[data-live-region="' + name + '"]')
          .forEach(function (region) {
            if (isBusy(region)) {
              complete = false;
              return;
            }
            region.innerHTML = html;
          });
      });
      if (complete) version = data.version;
    }

    async function refresh() {
      if (document.hidden) {
        schedule(interval || MAX_BACKOFF);
        return;
      }
      try {
        const response = await fetch(url, {
          headers: { Accept: "application/json" },
          cache: "no-store",
          credentials: "same-origin",
        });
        if (!response.ok) throw new Error("HTTP " + response.status);
        const data = await response.json();
        failures = 0;
        apply(data);
        interval = Number(data.interval || 0) * 1000;
        if (!interval) {
          stop();
          return;
        }
        schedule(socketOpen ? Math.max(interval, WS_POLL_INTERVAL) : interval);
      } catch (error) {
        failures += 1;
        const base = interval || 10000;
        schedule(Math.min(base * 2 ** failures, MAX_BACKOFF));
      }
    }

    function stop() {
      clearTimeout(timer);
      if (socket) socket.close();
      socket = null;
    }

    function connect(attempt) {
      const path = root.dataset.liveWs;
      if (!path || !("WebSocket" in window) || attempt >= WS_MAX_ATTEMPTS) {
        return;
      }
      const scheme = location.protocol === "https:" ? "wss://" : "ws://";
      try {
        socket = new WebSocket(scheme + location.host + path);
      } catch (error) {
        return;
      }
      let opened = false;
      socket.addEventListener("open", function () {
        opened = socketOpen = true;
      });
      socket.addEventListener("message", refresh);
      socket.addEventListener("close", function () {
        socketOpen = false;
        if (!interval) return; // match closed: nothing more to listen to
        const next = opened ? 0 : attempt + 1;
        setTimeout(function () {
          connect(next);
        }, Math.min(1000 * 2 ** (next + 1), MAX_BACKOFF));
      });
    }

    document.addEventListener("visibilitychange", function () {
      if (!document.hidden && interval) refresh();
    });

    if (interval) {
      connect(0);
      schedule(interval);
    }
  }
})();
