sap.ui.define(["sap/ui/core/mvc/Controller"], function (Controller) {
    "use strict";

    var LS_SESS = "cf-sessions";
    var LS_USER = "cf-user";
    var ICONS = {
        chat: '<svg class="sess-icon" width="13" height="13" viewBox="0 0 24 24" fill="currentColor"><path d="M20 2H4c-1.1 0-2 .9-2 2v18l4-4h14c1.1 0 2-.9 2-2V4c0-1.1-.9-2-2-2z"/></svg>',
        send: '<svg viewBox="0 0 24 24"><path d="M2 21l21-9L2 3v7l15 2-15 2z"/></svg>',
        plus: '<svg viewBox="0 0 24 24" width="15" height="15" fill="#6058E0"><path d="M19 13h-6v6h-2v-6H5v-2h6V5h2v6h6v2z"/></svg>',
        noHist: '<svg width="32" height="32" viewBox="0 0 24 24" fill="currentColor"><path d="M13 3a9 9 0 1 0 .001 18.001A9 9 0 0 0 13 3zm0 16c-3.87 0-7-3.13-7-7s3.13-7 7-7 7 3.13 7 7-3.13 7-7 7zm.5-11H12v6l5.25 3.15.75-1.23-4.5-2.67V8z"/></svg>'
    };

    function lsGet(k)    { try { return JSON.parse(localStorage.getItem(k)); } catch(e) { return null; } }
    function lsSet(k, v) { localStorage.setItem(k, JSON.stringify(v)); }
    function esc(t)      { return String(t).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;"); }
    function hhmm()      { return new Date().toLocaleTimeString([], {hour:"2-digit", minute:"2-digit"}); }
    function dateStr(ts) { return new Date(ts).toLocaleDateString([], {month:"short", day:"numeric"}); }

    /* ═══════════════════════════════════════ */
    return Controller.extend("coforge.ai.controller.Main", {

        onInit: function () {
            this._sessionId = null;
            this._msgCount  = 0;
            this._lastData  = null;

            /* Globals for HTML onclick */
            window.cfSend      = this._sendFromInput.bind(this);
            window.cfNewChat   = this._newSession.bind(this);
            window.cfLoadSess  = this._loadSession.bind(this);
            window.cfDelSess   = this._deleteSession.bind(this);
            window.cfToggle    = this._toggleSidebar.bind(this);
            window.cfHint      = function (t) {
                var ta = document.getElementById("cf-ta");
                if (ta) { ta.value = t; ta.focus(); }
            };
        },

        onAfterRendering: function () {
            /* DOM sentinel — only build once regardless of re-render cycles */
            var shell = document.getElementById("cf-app");
            if (!shell || document.getElementById("coforge-messages")) return;

            shell.innerHTML = this._buildLayout();

            /* Restore sidebar state */
            if (lsGet("cf-sidebar-hidden")) {
                var sb = document.querySelector(".cf-sidebar");
                if (sb) sb.classList.add("collapsed");
            }

            /* Render existing history (no new session yet) */
            this._renderSessions();

            /* Start a fresh session and show welcome */
            this._sessionId = "s_" + Date.now();
            this._msgCount  = 0;
            var self = this;
            setTimeout(function () {
                self._botMsg(
                    "Hello! I'm your <strong>SAP Sales Order Assistant</strong>.\n\n" +
                    "I can help you with:\n" +
                    "📦  Create a new sales order\n" +
                    "🔍  Check order status\n" +
                    "💰  Get material price\n\n" +
                    "Try one of the suggestions below:"
                );
                self._hints();
            }, 280);
        },

        /* ── Send ─────────────────────────────── */
        _sendFromInput: function () {
            var ta = document.getElementById("cf-ta");
            if (!ta) return;
            var text = ta.value.trim();
            if (!text) return;
            ta.value = ""; ta.style.height = "44px";
            this._handleSend(text);
        },

        _handleSend: function (text) {
            /* First message in this session → create history entry */
            if (this._msgCount === 0) {
                var title = text.length > 44 ? text.substring(0, 44) + "…" : text;
                var sessions = lsGet(LS_SESS) || [];
                sessions.unshift({ id: this._sessionId, title: title, ts: Date.now() });
                if (sessions.length > 40) sessions = sessions.slice(0, 40);
                lsSet(LS_SESS, sessions);
                this._renderSessions();
                this._setTitle(title);
            }
            this._msgCount++;

            this._userMsg(text);
            this._showTyping();

            jQuery.ajax({
                url: "/chat", method: "POST", contentType: "application/json",
                data: JSON.stringify({ message: text }),
                success: function (r) {
                    this._hideTyping();
                    this._lastData = r.data;
                    this._botMsg(r.response || "Done.");
                    if (text === "/data") return;
                }.bind(this),
                error: function () {
                    this._hideTyping();
                    this._botMsg("Sorry, I couldn't reach the server. Please try again.");
                }.bind(this)
            });
        },

        /* ── Messages ─────────────────────────── */
        _userMsg: function (text) {
            var u = lsGet(LS_USER) || { initials:"YOU" };
            this._add(
                "<div class='msg-row user-row'>" +
                  "<div class='msg-bub usr-bub'>" +
                    "<div class='msg-text'>" + esc(text) + "</div>" +
                    "<div class='msg-time'>" + hhmm() + "</div>" +
                  "</div>" +
                  "<div class='msg-av usr-av'>" + esc(u.initials) + "</div>" +
                "</div>"
            );
        },

        _botMsg: function (html) {
            this._add(
                "<div class='msg-row'>" +
                  "<div class='msg-av bot-av'>✦</div>" +
                  "<div class='msg-bub bot-bub'>" +
                    "<div class='msg-from'>Coforge AI</div>" +
                    "<div class='msg-text'>" + html.replace(/\n/g,"<br>") + "</div>" +
                    "<div class='msg-time'>" + hhmm() + "</div>" +
                  "</div>" +
                "</div>"
            );
        },

        _hints: function () {
            var chips = ["Check status of order 5","Create order for customer 17100001","Price of material FG0512"];
            var h = "<div class='hint-row'>";
            chips.forEach(function (c) {
                h += "<span class='hint-chip' onclick='cfHint(\"" + c.replace(/"/g,"&quot;") + "\")'>" + esc(c) + "</span>";
            });
            this._add(h + "</div>");
        },

        _showTyping: function () {
            this._add("<div class='msg-row' id='typingRow'>" +
              "<div class='msg-av bot-av'>✦</div>" +
              "<div class='msg-bub bot-bub'><div class='typing-wrap'>" +
                "<div class='typing-d'></div><div class='typing-d'></div><div class='typing-d'></div>" +
              "</div></div></div>");
        },
        _hideTyping: function () { var e = document.getElementById("typingRow"); if (e) e.remove(); },

        _add: function (html) {
            var el = document.getElementById("coforge-messages");
            if (el) { el.insertAdjacentHTML("beforeend", html); this._scroll(); }
        },
        _scroll: function () {
            var el = document.getElementById("cf-msgs");
            if (el) { el.scrollTop = el.scrollHeight; setTimeout(function(){el.scrollTop=el.scrollHeight;},60); }
        },

        /* ── Sessions ─────────────────────────── */
        _newSession: function () {
            this._sessionId = "s_" + Date.now();
            this._msgCount  = 0;
            this._lastData  = null;
            var msgs = document.getElementById("coforge-messages");
            if (msgs) msgs.innerHTML = "";
            this._setTitle("New Conversation");
            /* Mark no active session */
            document.querySelectorAll(".cf-sess").forEach(function (el) { el.classList.remove("active"); });
            var self = this;
            setTimeout(function () { self._botMsg("How can I help you with your SAP Sales Orders?"); self._hints(); }, 150);
        },

        _loadSession: function (id) {
            document.querySelectorAll(".cf-sess").forEach(function (el) {
                el.classList.toggle("active", el.dataset.id === id);
            });
            var sessions = lsGet(LS_SESS) || [];
            var s = sessions.find(function (x) { return x.id === id; });
            if (s) this._setTitle(s.title);
            /* In a real app, reload saved messages here */
        },

        _deleteSession: function (id, event) {
            if (event) event.stopPropagation();
            var sessions = (lsGet(LS_SESS) || []).filter(function (s) { return s.id !== id; });
            lsSet(LS_SESS, sessions);
            this._renderSessions();
            /* If we deleted the current session, start new */
            if (id === this._sessionId) this._newSession();
        },

        _renderSessions: function () {
            var list = document.getElementById("cf-sessions");
            if (!list) return;
            var sessions = lsGet(LS_SESS) || [];
            var cur = this._sessionId;

            if (!sessions.length) {
                list.innerHTML = "<div class='cf-no-sess'>" +
                    "<div>" + ICONS.noHist + "</div>No chat history yet</div>";
                return;
            }

            list.innerHTML = sessions.map(function (s) {
                var active = s.id === cur ? " active" : "";
                return "<div class='cf-sess" + active + "' data-id='" + s.id +
                       "' onclick='cfLoadSess(\"" + s.id + "\")'>" +
                       ICONS.chat +
                       "<span class='cf-sess-title'>" + esc(s.title) + "</span>" +
                       "<span class='cf-sess-date'>" + dateStr(s.ts) + "</span>" +
                       "<button class='cf-sess-del' onclick='cfDelSess(\"" + s.id + "\",event)' title='Delete'>×</button>" +
                       "</div>";
            }).join("");
        },

        _setTitle: function (t) {
            var el = document.getElementById("cf-title");
            if (el) el.textContent = t;
        },

        _toggleSidebar: function () {
            var sb = document.querySelector(".cf-sidebar");
            if (!sb) return;
            sb.classList.toggle("collapsed");
            lsSet("cf-sidebar-hidden", sb.classList.contains("collapsed"));
        },

        /* ── Layout ───────────────────────────── */
        _buildLayout: function () {
            var u = lsGet(LS_USER) || { name:"SAP User", initials:"SU", role:"S/4HANA Cloud" };
            return (
            /* Sidebar */
            "<div class='cf-sidebar'>" +
              "<div class='cf-brand-row'>" +
                "<div class='cf-brand'>" +
                  "<div class='cf-brand-icon'>✦</div>" +
                  "<span class='cf-brand-name'>Coforge AI</span>" +
                "</div>" +
                "<button class='cf-new-btn' onclick='cfNewChat()' title='New chat'>" + ICONS.plus + "</button>" +
              "</div>" +
              "<div class='cf-sect-label'>Chat History</div>" +
              "<div class='cf-sessions' id='cf-sessions'></div>" +
              "<div class='cf-user-card'>" +
                "<div class='cf-user-av'>" + esc(u.initials) + "</div>" +
                "<div><div class='cf-user-name'>" + esc(u.name) + "</div>" +
                "<div class='cf-user-role'>" + esc(u.role) + "</div></div>" +
              "</div>" +
            "</div>" +
            /* Chat */
            "<div class='cf-chat'>" +
              "<div class='cf-chat-hdr'>" +
                "<button class='cf-burger' onclick='cfToggle()' title='Toggle sidebar'>" +
                  "<span></span><span></span><span></span>" +
                "</button>" +
                "<span class='cf-chat-title' id='cf-title'>New Conversation</span>" +
                "<div class='cf-online'><span class='cf-dot'></span>Connected to SAP</div>" +
              "</div>" +
              "<div class='cf-msgs' id='cf-msgs'><div id='coforge-messages'></div></div>" +
              "<div class='cf-input-bar'>" +
                "<div class='cf-input-row'>" +
                  "<textarea id='cf-ta' class='cf-ta' rows='1' " +
                  "placeholder='Ask about sales orders… (Enter to send, Shift+Enter for new line)' " +
                  "oninput='this.style.height=\"44px\";this.style.height=Math.min(this.scrollHeight,120)+\"px\"' " +
                  "onkeydown='if(event.key===\"Enter\"&&!event.shiftKey){event.preventDefault();cfSend();}'></textarea>" +
                  "<button class='cf-send' onclick='cfSend()' title='Send'>" + ICONS.send + "</button>" +
                "</div>" +
                "<div class='cf-powered'>Powered by OpenAI &nbsp;•&nbsp; SAP S/4HANA Public Cloud</div>" +
              "</div>" +
            "</div>"
            );
        }
    });
});
