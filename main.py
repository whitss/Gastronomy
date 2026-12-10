from pathlib import Path
from kivy.app import App
from kivy.uix.screenmanager import ScreenManager

from classes import AuthScreen, HomeScreen, MessagePopup
from functions import (
    approve_suggestion,
    authenticate_user,
    ensure_recipes_file,
    ensure_suggestions_file,
    ensure_users_file,
    get_pending_suggestions,
    get_recipe_recommendations,
    register_client,
    reject_suggestion,
    save_suggestion_image,
    submit_meal_suggestion,
)
import texts as t


class GastronomyApp(App):
    def build(self):
        self.title = t.APP_TITLE
        ensure_users_file()
        ensure_recipes_file()
        ensure_suggestions_file()

        self.sm = ScreenManager()

        self.auth_screen = AuthScreen(
            name="auth",
            on_login_submit=self.handle_login,
            on_signup_submit=self.handle_signup,
        )
        self.home_screen = HomeScreen(
            name="home",
            on_logout=self.handle_logout,
            get_recommendations_fn=get_recipe_recommendations,
            images_source_start_dir=str(Path.home()),
            save_image_fn=save_suggestion_image,
            submit_suggestion_fn=self._on_submit_suggestion,
            get_pending_suggestions_fn=get_pending_suggestions,
            approve_suggestion_fn=approve_suggestion,
            reject_suggestion_fn=reject_suggestion,
        )

        self.sm.add_widget(self.auth_screen)
        self.sm.add_widget(self.home_screen)
        self.sm.current = "auth"
        return self.sm

    def _on_submit_suggestion(self, title: str, ingredients: list[str], steps_raw: str, image_path: str):
        username = self.home_screen.current_user.username if self.home_screen.current_user else "cliente"
        return submit_meal_suggestion(
            title=title,
            ingredients=ingredients,
            steps_raw=steps_raw,
            image_path=image_path,
            suggested_by=username,
        )

    def handle_login(self, identifier: str, password: str, expected_role: str):
        ok, message, user = authenticate_user(identifier, password, expected_role)
        if not ok or user is None:
            MessagePopup(title=t.APP_TITLE, message=message).open()
            return

        self.auth_screen.clear_inputs()
        self.home_screen.set_user(user)
        self.sm.current = "home"

    def handle_signup(self, username: str, email: str, password: str, confirm_password: str):
        ok, message = register_client(username, email, password, confirm_password)
        MessagePopup(title=t.APP_TITLE, message=message).open()

        if ok:
            self.auth_screen.clear_inputs()
            self.auth_screen.set_mode("client_login")

    def handle_logout(self):
        self.sm.current = "auth"
        self.auth_screen.set_mode("client_login")


if __name__ == "__main__":
    GastronomyApp().run()