"""
main.py
=======
Angkor Mystery: បណ្តាសាផែនទីបុរាណ
Entry point for the modular package structure.

Run with:
    python main.py
"""

import sys
import os
import pygame

# ── Bootstrap: ensure Game/ is on the path so 'angkor' is importable ─────────
_GAME_DIR = os.path.dirname(os.path.abspath(__file__))
if _GAME_DIR not in sys.path:
    sys.path.insert(0, _GAME_DIR)

# ── Import package (after path setup) ─────────────────────────────────────────
try:
    from angkor.exceptions import InitError, AngkorError
    from angkor import constants as C
    from angkor.audio import AudioManager
    from angkor.states.main_menu import MainMenu
    from angkor.states.gameplay  import Gameplay
except ImportError as exc:
    print(f"[main] FATAL — package import failed: {exc}")
    sys.exit(1)


# ── Main entry point ──────────────────────────────────────────────────────────
def main() -> None:
    """
    Initialise pygame, build the game states, and run the main loop.

    Raises:
        InitError   – if the display cannot be created.
        AngkorError – any unhandled game-level error (logged, then exits).
    """
    # ── pygame init ───────────────────────────────────────────────────────────
    try:
        pygame.init()
        pygame.display.set_caption("Angkor Mystery: បណ្តាសាផែនទីបុរាណ")
        screen = pygame.display.set_mode((C.WIDTH, C.HEIGHT))
        clock  = pygame.time.Clock()
    except pygame.error as exc:
        raise InitError(str(exc)) from exc

    # ── Populate SKILLS dict now that pygame is ready ─────────────────────────
    C.SKILLS.update(C.build_skills_dict())

    # ── Fonts ─────────────────────────────────────────────────────────────────
    try:
        font_title = pygame.font.SysFont("serif", 48, bold=True)
        font_ui    = pygame.font.SysFont("arial", 24)
    except Exception:
        font_title = pygame.font.Font(None, 48)
        font_ui    = pygame.font.Font(None, 24)

    # ── Game states ───────────────────────────────────────────────────────────
    try:
        main_menu = MainMenu(screen, font_title, font_ui)
        gameplay  = Gameplay(screen, font_ui)
    except AngkorError as exc:
        print(f"[main] State init error: {exc}")
        pygame.quit()
        sys.exit(1)

    # ── Audio ─────────────────────────────────────────────────────────────────
    AudioManager.get_instance().play_bgm("menu_bgm.wav")

    current_state = C.STATE_MAIN_MENU
    running = True

    # ── Main loop ─────────────────────────────────────────────────────────────
    while running:
        try:
            dt_ms = clock.tick(C.FPS)
            dt    = min(dt_ms / 1000.0, 0.05)   # cap to avoid spiral-of-death

            # ── Events ───────────────────────────────────────────────────────
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False

                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        if current_state == C.STATE_MAIN_MENU:
                            if main_menu.show_controls or main_menu.show_credits:
                                main_menu.show_controls = False
                                main_menu.show_credits  = False
                            else:
                                running = False
                        else:
                            running = False

                if current_state == C.STATE_MAIN_MENU:
                    try:
                        result = main_menu.handle_event(event)
                        if result == "play":
                            current_state = C.STATE_GAMEPLAY
                            gameplay._update_level_bgm()
                        elif result == "quit":
                            running = False
                    except AngkorError as exc:
                        print(f"[main] Menu event error: {exc}")

                elif current_state == C.STATE_GAMEPLAY:
                    if event.type == pygame.KEYDOWN:
                        try:
                            gameplay.handle_keydown(event.key)
                        except AngkorError as exc:
                            print(f"[main] Gameplay keydown error: {exc}")

            # ── Update ────────────────────────────────────────────────────────
            if current_state == C.STATE_MAIN_MENU:
                try:
                    main_menu.update(dt)
                except AngkorError as exc:
                    print(f"[main] Menu update error: {exc}")

            elif current_state == C.STATE_GAMEPLAY:
                try:
                    gameplay.update(dt)
                except AngkorError as exc:
                    print(f"[main] Gameplay update error: {exc}")

            # ── Render ────────────────────────────────────────────────────────
            if current_state == C.STATE_MAIN_MENU:
                try:
                    main_menu.render()
                except AngkorError as exc:
                    print(f"[main] Menu render error: {exc}")

            elif current_state == C.STATE_GAMEPLAY:
                try:
                    gameplay.render()
                except AngkorError as exc:
                    print(f"[main] Gameplay render error: {exc}")

            pygame.display.flip()

        except KeyboardInterrupt:
            print("[main] Interrupted by user.")
            running = False
        except AngkorError as exc:
            # Log but keep running — non-fatal game error
            print(f"[main] Non-fatal AngkorError: {exc}")
        except Exception as exc:
            # Unexpected error: log and attempt graceful shutdown
            print(f"[main] UNEXPECTED ERROR: {type(exc).__name__}: {exc}")
            running = False

    # ── Cleanup ───────────────────────────────────────────────────────────────
    try:
        pygame.quit()
    except Exception:
        pass
    sys.exit(0)


if __name__ == "__main__":
    try:
        main()
    except InitError as exc:
        print(f"[main] Startup failed: {exc}")
        sys.exit(1)
    except AngkorError as exc:
        print(f"[main] Fatal game error: {exc}")
        sys.exit(1)
