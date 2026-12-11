from pathlib import Path
from typing import Optional
from kivy.app import App
from kivy.lang import Builder
from kivy.uix.screenmanager import ScreenManager

from classes import (
    AccountSettingsScreen,
    AuthScreen,
    HomeScreen,
    MessagePopup,
    Recipe,
    RecipeDetailScreen,
    User,
)
from functions import (
    approve_suggestion,
    authenticate_user,
    ensure_recipes_file,
    ensure_session_file,
    ensure_suggestions_file,
    ensure_users_file,
    get_pending_suggestions,
    get_persisted_user,
    get_recipe_recommendations,
    load_session_config,
    register_client,
    reject_suggestion,
    save_session_config,
    save_suggestion_image,
    submit_meal_suggestion,
    update_user_email,
    update_user_password,
    update_user_username,
)
import texts as t


class GastronomyApp(App):
    def build(self):
        self.title = t.APP_TITLE
        style_path = Path(__file__).resolve().parent / "style.kv"
        if style_path.is_file():
            Builder.load_file(str(style_path))

        self.current_user: Optional[User] = None
        self.sm = ScreenManager()

        self.auth_screen = AuthScreen(
            name="auth",
            on_login_submit=self.handle_login,
            on_signup_submit=self.handle_signup,
        )
        self.home_screen = HomeScreen(
            name="home",
            on_open_settings=self.open_account_settings,
            on_open_recipe=self.open_recipe_detail,
            get_recommendations_fn=get_recipe_recommendations,
            images_source_start_dir=str(Path.home()),
            save_image_fn=save_suggestion_image,
            submit_suggestion_fn=self._on_submit_suggestion,
            get_pending_suggestions_fn=get_pending_suggestions,
            approve_suggestion_fn=approve_suggestion,
            reject_suggestion_fn=reject_suggestion,
        )
        self.account_settings_screen = AccountSettingsScreen(
            name="account_settings",
            on_back=self.back_from_settings,
            on_logout=self.handle_logout,
            update_username_fn=self._handle_update_username,
            update_email_fn=self._handle_update_email,
            update_password_fn=self._handle_update_password,
            set_keep_session_fn=self._handle_set_keep_session,
        )
        self.recipe_detail_screen = RecipeDetailScreen(
            name="recipe_detail",
            on_back=self.back_from_recipe_detail,
        )

        self.sm.add_widget(self.auth_screen)
        self.sm.add_widget(self.home_screen)
        self.sm.add_widget(self.account_settings_screen)
        self.sm.add_widget(self.recipe_detail_screen)

        persisted_user = get_persisted_user()
        if persisted_user:
            self._enter_home(persisted_user)
        else:
            self.sm.current = "auth"

        return self.sm

    def _enter_home(self, user: User):
        self.current_user = user
        self.home_screen.set_user(user)
        self.sm.current = "home"

    def open_account_settings(self):
        if not self.current_user:
            return
        cfg = load_session_config()
        keep_active = bool(cfg["keep_session"] and cfg["username"] and str(cfg["username"]).lower() == self.current_user.username.lower())
        self.account_settings_screen.load_user_state(self.current_user, keep_active)
        self.sm.current = "account_settings"

    def back_from_settings(self):
        if self.current_user:
            self.home_screen.set_user(self.current_user)
        self.sm.current = "home"

    def open_recipe_detail(self, recipe: Recipe):
        self.recipe_detail_screen.set_recipe(recipe)
        self.sm.current = "recipe_detail"

    def back_from_recipe_detail(self):
        self.sm.current = "home"
        if self.current_user and self.home_screen.active_role_view == "client":
            self.home_screen.show_client_subview("cook")

    def _handle_update_username(self, new_username: str):
        if not self.current_user:
            return False, t.MSG_INVALID_CREDENTIALS, None
        ok, msg, updated = update_user_username(self.current_user.username, new_username)
        if ok and updated:
            self.current_user = updated
        return ok, msg, updated

    def _handle_update_email(self, new_email: str):
        if not self.current_user:
            return False, t.MSG_INVALID_CREDENTIALS, None
        ok, msg, updated = update_user_email(self.current_user.username, new_email)
        if ok and updated:
            self.current_user = updated
        return ok, msg, updated

    def _handle_update_password(self, cur_pw: str, new_pw: str, conf_pw: str):
        if not self.current_user:
            return False, t.MSG_INVALID_CREDENTIALS
        return update_user_password(self.current_user.username, cur_pw, new_pw, conf_pw)

    def _handle_set_keep_session(self, keep: bool):
        username = self.current_user.username if (keep and self.current_user) else None
        save_session_config(keep, username)
        return True, t.MSG_SESSION_PREF_UPDATED

    def _on_submit_suggestion(self, title: str, ingredients: list[str], steps_raw: str, image_path: str):
        username = self.current_user.username if self.current_user else "cliente"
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

        cfg = load_session_config()
        if cfg["keep_session"]:
            save_session_config(True, user.username)

        self.auth_screen.clear_inputs()
        self._enter_home(user)

    def handle_signup(self, username: str, email: str, password: str, confirm_password: str):
        ok, message = register_client(username, email, password, confirm_password)
        MessagePopup(title=t.APP_TITLE, message=message).open()

        if ok:
            self.auth_screen.clear_inputs()
            self.auth_screen.set_mode("client_login")

    def handle_logout(self):
        save_session_config(False, None)
        self.current_user = None
        self.sm.current = "auth"
        self.auth_screen.set_mode("client_login")


if __name__ == "__main__":
    GastronomyApp().run()