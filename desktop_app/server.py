"""Serwer lokalnej aplikacji i API Marketplace (wyłącznie localhost)."""
import json
import mimetypes
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from desktop_app.plugin_manager import PluginError, PluginManager
from desktop_app.plugin_runtime import PluginRuntime
from desktop_app.robot_control import RobotControl
from desktop_app.ai_control import AIControl
from ai.personality import PersonalityManager
from desktop_app.visual_programming import simulate_program
from desktop_app.skill_library import SkillLibrary
from desktop_app.plugin_reviews import PluginReviews
from desktop_app.ide_integration import get_ide_asset, ide_status
from desktop_app.ide_runtime import execute_ide_program

APP_DIR = Path(__file__).resolve().parent
WEB_DIR = APP_DIR / "web"


class RobotRequestHandler(BaseHTTPRequestHandler):
    manager = PluginManager()
    runtime = PluginRuntime(manager)
    robot = RobotControl()
    ai = AIControl()
    personality = PersonalityManager()
    skills = SkillLibrary()
    reviews = PluginReviews()

    def log_message(self, format_string, *args):
        print("[APP]", format_string % args)

    def _json(self, payload, status=200):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _body(self, max_bytes=16_384):
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            raise PluginError("Nieprawidłowy rozmiar żądania.")
        if length < 0 or length > max_bytes:
            limit_label = "7 MB" if max_bytes > 16_384 else "16 KB"
            raise PluginError(f"Żądanie przekracza limit {limit_label}.")
        try:
            data = json.loads(self.rfile.read(length).decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            raise PluginError("Treść żądania musi być poprawnym JSON-em.") from error
        if not isinstance(data, dict):
            raise PluginError("Treść żądania musi być obiektem JSON.")
        return data

    def do_GET(self):
        parsed = urlparse(self.path)
        query = parse_qs(parsed.query)
        try:
            if parsed.path == "/api/ide/status":
                self._json(ide_status())
                return
            if parsed.path == "/api/status":
                self._json({
                    "application": "Robot Humanoidalny",
                    "status": "running",
                    "plugin_count": len(self.manager.list_installed()),
                    "marketplace_count": len(self.manager.marketplace()),
                    "execution_mode": "approved-subprocess",
                    "robot": self.robot.status(),
                })
                return
            if parsed.path == "/api/personality":
                self._json(self.personality.status())
                return
            if parsed.path == "/api/skills":
                self._json({"skills": self.skills.list()})
                return
            if parsed.path == "/api/plugin-reviews":
                self._json(self.reviews.summary(query.get("id", [""])[0]))
                return
            if parsed.path == "/api/robot/status":
                self._json(self.robot.status())
                return
            if parsed.path == "/api/ai/status":
                self._json(self.ai.status())
                return
            if parsed.path == "/api/ai/memory":
                self._json(self.ai.memory())
                return
            if parsed.path == "/api/plugins":
                self._json({"plugins": self.manager.list_installed()})
                return
            if parsed.path == "/api/marketplace":
                self._json({
                    "plugins": self.manager.marketplace(
                        query.get("q", [""])[0],
                        query.get("category", [""])[0],
                    )
                })
                return
            if parsed.path.startswith("/api/"):
                self._json({"error": "Nie znaleziono endpointu."}, 404)
                return
            if parsed.path == "/ide" or parsed.path.startswith("/ide/"):
                self._ide_static(parsed.path)
                return
            self._static(parsed.path)
        except PluginError as error:
            self._json({"error": str(error)}, 400)
        except (ValueError, RuntimeError, TimeoutError, ConnectionError, ImportError) as error:
            self._json({"error": str(error)}, 400)
        except Exception as error:
            self._json({"error": "Błąd usługi: {}".format(error)}, 500)

    def do_POST(self):
        parsed = urlparse(self.path)
        try:
            body_limit = 7 * 1024 * 1024 if parsed.path == "/api/ai/vision" else 16_384
            data = self._body(max_bytes=body_limit)
            if parsed.path == "/api/plugins/install":
                result = self.manager.install(data.get("id", ""))
            elif parsed.path == "/api/plugins/install-github":
                result = self.manager.install_from_github(
                    data.get("repository", ""), data.get("ref", "main"),
                    data.get("subdirectory", "")
                )
            elif parsed.path == "/api/personality/profile":
                result = self.personality.set_profile(data.get("profile", ""))
            elif parsed.path == "/api/personality/proactive":
                result = self.personality.set_proactive(data.get("enabled"))
            elif parsed.path == "/api/visual-programming/simulate":
                result = simulate_program(data.get("program"), data.get("distance_cm"))
            elif parsed.path == "/api/skills/save":
                result = self.skills.save(data.get("name", ""), data.get("steps"), data.get("description", ""))
            elif parsed.path == "/api/plugins/review":
                result = self.reviews.rate(data.get("id", ""), data.get("rating"), data.get("review", ""))
            elif parsed.path == "/api/ide/execute":
                result = execute_ide_program(
                    data.get("program"), self.robot,
                    physical_approval=data.get("physical_approval", False)
                )
            elif parsed.path == "/api/robot/connect":
                result = self.robot.connect()
            elif parsed.path == "/api/robot/disconnect":
                result = self.robot.disconnect()
            elif parsed.path == "/api/robot/motor":
                result = self.robot.motor(
                    int(data.get("target", -1)), int(data.get("motor", -1)),
                    int(data.get("speed", 0))
                )
            elif parsed.path == "/api/robot/motion/pose":
                result = self.robot.motion_pose(data.get("commands"))
            elif parsed.path == "/api/robot/stop":
                result = self.robot.stop()
            elif parsed.path == "/api/robot/emotion":
                result = self.robot.emotion(data.get("emotion", ""))
            elif parsed.path == "/api/robot/gaze":
                result = self.robot.gaze(data.get("offset", 0))
            elif parsed.path == "/api/ai/chat":
                result = self.ai.chat(data.get("message", ""))
            elif parsed.path == "/api/ai/voice":
                result = self.ai.voice(data.get("language", "auto"), data.get("provider", "auto"))
            elif parsed.path == "/api/ai/vision":
                result = self.ai.vision(data.get("image", ""), data.get("prompt", "Opisz, co widzisz."))
            elif parsed.path == "/api/ai/provider":
                result = self.ai.set_provider(data.get("name", ""))
            elif parsed.path == "/api/ai/fallback":
                result = self.ai.set_fallback(data.get("enabled", True))
            elif parsed.path == "/api/ai/tts/stop":
                result = self.ai.stop_speech()
            elif parsed.path == "/api/ai/tts":
                result = self.ai.set_tts(
                    data.get("enabled"), data.get("provider"), data.get("language")
                )
            elif parsed.path == "/api/ai/memory":
                result = self.ai.remember(data.get("content", ""), data.get("category", "użytkownik"))
            elif parsed.path == "/api/ai/reset":
                result = self.ai.reset()
            elif parsed.path == "/api/plugins/enable":
                result = self.manager.enable(
                    data.get("id", ""), data.get("granted_permissions", [])
                )
            elif parsed.path == "/api/plugins/approve-execution":
                result = self.manager.approve_execution(data.get("id", ""), data.get("approved", False))
            elif parsed.path == "/api/plugins/run":
                result = self.runtime.run(data.get("id", ""), data.get("action", "run"), data.get("payload", {}))
            elif parsed.path == "/api/plugins/disable":
                result = self.manager.disable(data.get("id", ""))
            elif parsed.path == "/api/plugins/uninstall":
                result = self.manager.uninstall(data.get("id", ""))
            else:
                self._json({"error": "Nie znaleziono endpointu."}, 404)
                return
            self._json({"ok": True, "result": result})
        except PluginError as error:
            self._json({"ok": False, "error": str(error)}, 400)
        except OSError as error:
            self._json({"ok": False, "error": f"Błąd operacji na plikach lub połączeniu: {error}"}, 500)
        except (ValueError, RuntimeError, TimeoutError, ConnectionError, ImportError) as error:
            self._json({"ok": False, "error": str(error)}, 400)
        except Exception as error:
            self._json({"ok": False, "error": "Nieoczekiwany błąd: {}".format(error)}, 500)


    def _ide_static(self, request_path):
        try:
            target = get_ide_asset(request_path)
        except ValueError:
            self.send_error(403)
            return
        if target is None:
            content = (
                "<!doctype html><html lang='pl'><meta charset='utf-8'>"
                "<meta name='viewport' content='width=device-width,initial-scale=1'>"
                "<title>Robot Studio IDE</title>"
                "<body style='font:16px system-ui;max-width:760px;margin:10vh auto;padding:24px;"
                "background:#10141d;color:#edf2fa'>"
                "<h1>Pybricks Code nie został jeszcze zbudowany</h1>"
                "<p>W katalogu głównym repozytorium wykonaj:</p>"
                "<pre style='padding:16px;background:#1d2634;border-radius:8px;white-space:pre-wrap'>"
                "git submodule update --init --recursive"
                "\\npython tools/build_pybricks_ide.py</pre>"
                "<p>Wymagany jest Node.js 20 lub nowszy oraz dostęp do internetu przy pierwszej kompilacji.</p>"
                "<p>Po zbudowaniu odśwież tę stronę.</p></body></html>"
            ).encode("utf-8")
            self.send_response(503)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(content)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(content)
            return
        content = target.read_bytes()
        content_type = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
        if content_type.startswith("text/") or content_type in (
            "application/javascript", "application/json"
        ):
            content_type += "; charset=utf-8"
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.send_header(
            "Cache-Control",
            "no-cache" if target.name == "index.html" else "public, max-age=3600"
        )
        self.end_headers()
        self.wfile.write(content)

    def _static(self, request_path):
        relative = "index.html" if request_path in ("", "/") else request_path.lstrip("/")
        target = (WEB_DIR / relative).resolve()
        if WEB_DIR.resolve() not in target.parents and target != WEB_DIR.resolve():
            self.send_error(403)
            return
        if not target.is_file():
            self.send_error(404)
            return
        content = target.read_bytes()
        content_type = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
        if content_type.startswith("text/") or content_type in ("application/javascript", "application/json"):
            content_type += "; charset=utf-8"
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)


def main():
    host = os.getenv("ROBOT_APP_HOST", "127.0.0.1")
    port = int(os.getenv("ROBOT_APP_PORT", "8765"))
    if host not in ("127.0.0.1", "localhost", "::1"):
        raise SystemExit("Panel jest lokalny. ROBOT_APP_HOST musi wskazywać localhost.")
    server = ThreadingHTTPServer((host, port), RobotRequestHandler)
    print(f"Panel robota: http://{host}:{port}")
    print("Zatrzymaj serwer kombinacją Ctrl+C.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nZamykanie panelu...")
    finally:
        server.server_close()
        RobotRequestHandler.ai.close()


if __name__ == "__main__":
    main()
