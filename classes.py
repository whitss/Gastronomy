from pathlib import Path
from typing import Callable, Optional

from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.filechooser import FileChooserIconView
from kivy.uix.gridlayout import GridLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.screenmanager import Screen
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput

import texts as t


class User:
    """Representa un usuario de Gastronomy."""

    def __init__(self, username: str, email: str, password_hash: str, role: str = "client"):
        self.username = username
        self.email = email
        self.password_hash = password_hash
        self.role = role

    def to_dict(self) -> dict:
        return {
            "username": self.username,
            "email": self.email,
            "password_hash": self.password_hash,
            "role": self.role,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "User":
        return cls(
            username=data["username"],
            email=data["email"],
            password_hash=data["password_hash"],
            role=data.get("role", "client"),
        )


class Recipe:
    """Representa una receta aprobada dentro de data/recipes.json."""

    def __init__(
        self,
        recipe_id: str,
        title: str,
        ingredients: list[str],
        steps: list[str],
        image_path: str = "",
    ):
        self.recipe_id = recipe_id
        self.title = title
        self.ingredients = ingredients  # Guardados normalizados sin acentos ni caracteres especiales
        self.steps = steps
        self.image_path = image_path

    def to_dict(self) -> dict:
        return {
            "id": self.recipe_id,
            "title": self.title,
            "ingredients": self.ingredients,
            "steps": self.steps,
            "image_path": self.image_path,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Recipe":
        return cls(
            recipe_id=data["id"],
            title=data["title"],
            ingredients=list(data.get("ingredients", [])),
            steps=list(data.get("steps", [])),
            image_path=data.get("image_path", ""),
        )


class MealSuggestion:
    """Representa una comida sugerida por un cliente pendiente o revisada."""

    def __init__(
        self,
        suggestion_id: str,
        title: str,
        ingredients: list[str],
        steps: list[str],
        image_path: str = "",
        suggested_by: str = "",
        status: str = "pending",
    ):
        self.suggestion_id = suggestion_id
        self.title = title
        self.ingredients = ingredients  # Normalizados sin acentos ni caracteres especiales
        self.steps = steps
        self.image_path = image_path
        self.suggested_by = suggested_by
        self.status = status

    def to_dict(self) -> dict:
        return {
            "id": self.suggestion_id,
            "title": self.title,
            "ingredients": self.ingredients,
            "steps": self.steps,
            "image_path": self.image_path,
            "suggested_by": self.suggested_by,
            "status": self.status,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "MealSuggestion":
        return cls(
            suggestion_id=data["id"],
            title=data["title"],
            ingredients=list(data.get("ingredients", [])),
            steps=list(data.get("steps", [])),
            image_path=data.get("image_path", ""),
            suggested_by=data.get("suggested_by", ""),
            status=data.get("status", "pending"),
        )


class MessagePopup(Popup):
    """Ventana modal simple para mostrar avisos o errores."""

    def __init__(self, title: str, message: str, **kwargs):
        super().__init__(**kwargs)
        self.title = title
        self.size_hint = (0.8, 0.35)
        self.auto_dismiss = False

        layout = BoxLayout(orientation="vertical", padding=15, spacing=12)
        lbl = Label(text=message, text_size=(340, None), halign="center", valign="middle")
        btn = Button(text=t.BTN_CLOSE, size_hint_y=None, height=44)
        btn.bind(on_press=self.dismiss)

        layout.add_widget(lbl)
        layout.add_widget(btn)
        self.add_widget(layout)


class ConfirmPopup(Popup):
    """Ventana modal de confirmación Sí/No."""

    def __init__(self, title: str, message: str, on_confirm: Callable[[], None], **kwargs):
        super().__init__(**kwargs)
        self.title = title
        self.on_confirm = on_confirm
        self.size_hint = (0.82, 0.38)
        self.auto_dismiss = False

        layout = BoxLayout(orientation="vertical", padding=15, spacing=12)
        lbl = Label(text=message, text_size=(360, None), halign="center", valign="middle")

        actions = BoxLayout(orientation="horizontal", size_hint_y=None, height=44, spacing=10)
        btn_no = Button(text=t.BTN_NO)
        btn_yes = Button(text=t.BTN_YES)
        btn_no.bind(on_press=self.dismiss)
        btn_yes.bind(on_press=self._confirm_action)

        actions.add_widget(btn_no)
        actions.add_widget(btn_yes)

        layout.add_widget(lbl)
        layout.add_widget(actions)
        self.add_widget(layout)

    def _confirm_action(self, _instance):
        self.dismiss()
        self.on_confirm()


class ImagePickerPopup(Popup):
    """Selector de archivos para adjuntar la imagen de la comida sugerida."""

    def __init__(self, start_dir: str, on_select: Callable[[str], None], **kwargs):
        super().__init__(**kwargs)
        self.title = t.BTN_PICK_IMAGE
        self.on_select = on_select
        self.size_hint = (0.88, 0.85)
        self.auto_dismiss = False

        layout = BoxLayout(orientation="vertical", padding=12, spacing=10)
        self.chooser = FileChooserIconView(
            path=start_dir,
            filters=["*.png", "*.jpg", "*.jpeg"],
            multiselect=False,
        )
        layout.add_widget(self.chooser)

        bar = BoxLayout(orientation="horizontal", size_hint_y=None, height=44, spacing=10)
        btn_cancel = Button(text=t.BTN_NO)
        btn_ok = Button(text=t.BTN_CLOSE)
        btn_cancel.bind(on_press=self.dismiss)
        btn_ok.bind(on_press=self._accept)

        bar.add_widget(btn_cancel)
        bar.add_widget(btn_ok)
        layout.add_widget(bar)
        self.add_widget(layout)

    def _accept(self, _instance):
        if self.chooser.selection:
            selected_path = self.chooser.selection[0]
            self.dismiss()
            self.on_select(selected_path)
        else:
            MessagePopup(title=t.APP_TITLE, message=t.MSG_INVALID_IMAGE).open()


class RecipeCard(BoxLayout):
    """Tarjeta visual de una receta recomendada con imagen (o texto transparente si no hay imagen)."""

    def __init__(
        self,
        recipe: Recipe,
        exact_match: bool,
        missing_ingredients: list[str],
        **kwargs,
    ):
        super().__init__(orientation="horizontal", size_hint_y=None, height=150, padding=8, spacing=10, **kwargs)

        has_valid_image = bool(recipe.image_path) and Path(recipe.image_path).is_file()
        if has_valid_image:
            media_widget = Image(
                source=recipe.image_path,
                size_hint_x=None,
                width=120,
                allow_stretch=True,
                keep_ratio=True,
            )
        else:
            # Si no tiene imagen, solo mostrar un texto transparente en el lugar de la imagen
            media_widget = Label(
                text=t.LBL_TRANSPARENT_PLACEHOLDER,
                color=(0, 0, 0, 0),
                size_hint_x=None,
                width=120,
                halign="center",
                valign="middle",
            )

        info_box = BoxLayout(orientation="vertical", spacing=4)
        title_lbl = Label(
            text=recipe.title,
            bold=True,
            font_size="16sp",
            halign="left",
            valign="top",
            size_hint_y=None,
            height=26,
        )
        title_lbl.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], None)))

        ing_text = f"Ingredientes: {', '.join(recipe.ingredients)}"
        ing_lbl = Label(
            text=ing_text,
            font_size="12sp",
            halign="left",
            valign="top",
            size_hint_y=None,
            height=22,
        )
        ing_lbl.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], None)))

        extra_text = ""
        if not exact_match and missing_ingredients:
            extra_text = f"{t.LBL_MISSING_INGREDIENTS}: {', '.join(missing_ingredients)} | "

        steps_summary = " -> ".join(recipe.steps)
        steps_lbl = Label(
            text=f"{extra_text}Pasos: {steps_summary}",
            font_size="12sp",
            halign="left",
            valign="top",
        )
        steps_lbl.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], val[1])))

        info_box.add_widget(title_lbl)
        info_box.add_widget(ing_lbl)
        info_box.add_widget(steps_lbl)

        self.add_widget(media_widget)
        self.add_widget(info_box)


class AuthScreen(Screen):
    """Pantalla unificada para Login/Sign Up de clientes y Login de administradores."""

    def __init__(self, on_login_submit, on_signup_submit, **kwargs):
        super().__init__(**kwargs)
        self.on_login_submit = on_login_submit
        self.on_signup_submit = on_signup_submit
        self.mode = "client_login"
        self._build_ui()

    def _build_ui(self):
        root = BoxLayout(orientation="vertical", padding=24, spacing=14)

        header = BoxLayout(orientation="vertical", size_hint_y=None, height=70, spacing=4)
        header.add_widget(Label(text=t.APP_TITLE, font_size="28sp", bold=True))
        header.add_widget(Label(text=t.APP_SUBTITLE, font_size="15sp"))
        root.add_widget(header)

        tabs = BoxLayout(orientation="horizontal", size_hint_y=None, height=44, spacing=8)
        self.btn_client_login = Button(text=t.TAB_CLIENT_LOGIN)
        self.btn_client_signup = Button(text=t.TAB_CLIENT_SIGNUP)
        self.btn_admin_login = Button(text=t.TAB_ADMIN_LOGIN)

        self.btn_client_login.bind(on_press=lambda _: self.set_mode("client_login"))
        self.btn_client_signup.bind(on_press=lambda _: self.set_mode("client_signup"))
        self.btn_admin_login.bind(on_press=lambda _: self.set_mode("admin_login"))

        tabs.add_widget(self.btn_client_login)
        tabs.add_widget(self.btn_client_signup)
        tabs.add_widget(self.btn_admin_login)
        root.add_widget(tabs)

        self.form_box = BoxLayout(orientation="vertical", spacing=10)
        root.add_widget(self.form_box)

        self.submit_btn = Button(text=t.BTN_LOGIN, size_hint_y=None, height=48)
        self.submit_btn.bind(on_press=self._handle_submit)
        root.add_widget(self.submit_btn)

        self.add_widget(root)
        self.set_mode("client_login")

    def _make_field(self, label_text: str, hint_text: str, password: bool = False) -> tuple[BoxLayout, TextInput]:
        box = BoxLayout(orientation="vertical", size_hint_y=None, height=68, spacing=4)
        lbl = Label(text=label_text, halign="left", size_hint_y=None, height=22)
        lbl.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], None)))
        box.add_widget(lbl)
        inp = TextInput(hint_text=hint_text, password=password, multiline=False, size_hint_y=None, height=40)
        box.add_widget(inp)
        return box, inp

    def set_mode(self, mode: str):
        self.mode = mode
        self.form_box.clear_widgets()

        self.btn_client_login.disabled = mode == "client_login"
        self.btn_client_signup.disabled = mode == "client_signup"
        self.btn_admin_login.disabled = mode == "admin_login"

        if mode in ("client_login", "admin_login"):
            box_id, self.inp_identifier = self._make_field(t.LBL_IDENTIFIER, t.HINT_IDENTIFIER)
            box_pw, self.inp_password = self._make_field(t.LBL_PASSWORD, t.HINT_PASSWORD, password=True)
            self.form_box.add_widget(box_id)
            self.form_box.add_widget(box_pw)
            self.submit_btn.text = t.BTN_LOGIN
        else:
            box_user, self.inp_username = self._make_field(t.LBL_USERNAME, t.HINT_USERNAME)
            box_email, self.inp_email = self._make_field(t.LBL_EMAIL, t.HINT_EMAIL)
            box_pw, self.inp_password = self._make_field(t.LBL_PASSWORD, t.HINT_PASSWORD, password=True)
            box_cpw, self.inp_confirm_password = self._make_field(
                t.LBL_CONFIRM_PASSWORD, t.HINT_CONFIRM_PASSWORD, password=True
            )
            self.form_box.add_widget(box_user)
            self.form_box.add_widget(box_email)
            self.form_box.add_widget(box_pw)
            self.form_box.add_widget(box_cpw)
            self.submit_btn.text = t.BTN_SIGNUP

    def _handle_submit(self, _instance):
        if self.mode == "client_login":
            self.on_login_submit(
                identifier=self.inp_identifier.text,
                password=self.inp_password.text,
                expected_role="client",
            )
        elif self.mode == "admin_login":
            self.on_login_submit(
                identifier=self.inp_identifier.text,
                password=self.inp_password.text,
                expected_role="admin",
            )
        elif self.mode == "client_signup":
            self.on_signup_submit(
                username=self.inp_username.text,
                email=self.inp_email.text,
                password=self.inp_password.text,
                confirm_password=self.inp_confirm_password.text,
            )

    def clear_inputs(self):
        for child in self.form_box.walk():
            if isinstance(child, TextInput):
                child.text = ""


class WhatCanICookView(BoxLayout):
    """
    Vista '¿Qué puedo cocinar?':
    - Derecha: el cliente escribe e ingresa infinitos ingredientes (se normalizan sin acentos/especiales).
    - En tiempo real: recomienda hasta 3 recetas que solo usen esos ingredientes, y luego hasta 2
      recetas que usen esos ingredientes junto con otros ingredientes adicionales.
    """

    def __init__(self, get_recommendations_fn, **kwargs):
        super().__init__(orientation="horizontal", spacing=14, **kwargs)
        self.get_recommendations_fn = get_recommendations_fn
        self.client_ingredients: list[str] = []

        # Panel izquierdo: Recomendaciones en tiempo real (3 exactas + 2 con extras)
        left_panel = BoxLayout(orientation="vertical", size_hint_x=0.62, spacing=8)
        left_title = Label(text=t.TITLE_WHAT_CAN_I_COOK, font_size="20sp", bold=True, size_hint_y=None, height=32)
        left_panel.add_widget(left_title)

        self.results_scroll = ScrollView(do_scroll_x=False, do_scroll_y=True)
        self.results_container = BoxLayout(orientation="vertical", size_hint_y=None, spacing=10, padding=4)
        self.results_container.bind(minimum_height=self.results_container.setter("height"))
        self.results_scroll.add_widget(self.results_container)
        left_panel.add_widget(self.results_scroll)

        # Panel derecho: Entrada de infinitos ingredientes por el cliente
        right_panel = BoxLayout(orientation="vertical", size_hint_x=0.38, spacing=8)
        lbl_right = Label(text=t.LBL_YOUR_INGREDIENTS, bold=True, size_hint_y=None, height=28)
        lbl_right.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], None)))
        right_panel.add_widget(lbl_right)

        entry_row = BoxLayout(orientation="horizontal", size_hint_y=None, height=40, spacing=6)
        self.inp_ingredient = TextInput(
            hint_text=t.HINT_NEW_INGREDIENT,
            multiline=False,
        )
        self.inp_ingredient.bind(on_text_validate=lambda _: self.add_ingredient())
        btn_add = Button(text=t.BTN_ADD_INGREDIENT, size_hint_x=None, width=130)
        btn_add.bind(on_press=lambda _: self.add_ingredient())
        entry_row.add_widget(self.inp_ingredient)
        entry_row.add_widget(btn_add)
        right_panel.add_widget(entry_row)

        lbl_active = Label(text=t.LBL_ACTIVE_INGREDIENTS, bold=True, size_hint_y=None, height=24)
        lbl_active.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], None)))
        right_panel.add_widget(lbl_active)

        self.ingredients_scroll = ScrollView(do_scroll_x=False, do_scroll_y=True)
        self.ingredients_list = GridLayout(cols=1, size_hint_y=None, spacing=6)
        self.ingredients_list.bind(minimum_height=self.ingredients_list.setter("height"))
        self.ingredients_scroll.add_widget(self.ingredients_list)
        right_panel.add_widget(self.ingredients_scroll)

        self.add_widget(left_panel)
        self.add_widget(right_panel)
        self.refresh_recommendations()

    def add_ingredient(self):
        raw = self.inp_ingredient.text.strip()
        if not raw:
            return
        # Permite separar por comas si el usuario escribe varios de una vez
        for part in raw.split(","):
            token = part.strip()
            if token and token not in self.client_ingredients:
                self.client_ingredients.append(token)
        self.inp_ingredient.text = ""
        self._render_ingredient_chips()
        self.refresh_recommendations()

    def remove_ingredient(self, ing: str):
        if ing in self.client_ingredients:
            self.client_ingredients.remove(ing)
        self._render_ingredient_chips()
        self.refresh_recommendations()

    def _render_ingredient_chips(self):
        self.ingredients_list.clear_widgets()
        for ing in self.client_ingredients:
            row = BoxLayout(orientation="horizontal", size_hint_y=None, height=34, spacing=6)
            lbl = Label(text=ing, halign="left")
            lbl.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], None)))
            btn = Button(text=t.BTN_REMOVE, size_hint_x=None, width=80)
            btn.bind(on_press=lambda _, item=ing: self.remove_ingredient(item))
            row.add_widget(lbl)
            row.add_widget(btn)
            self.ingredients_list.add_widget(row)

    def _add_section_header(self, text: str):
        lbl = Label(
            text=text,
            bold=True,
            font_size="15sp",
            halign="left",
            size_hint_y=None,
            height=28,
        )
        lbl.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], None)))
        self.results_container.add_widget(lbl)

    def _add_empty_note(self, text: str):
        lbl = Label(
            text=text,
            font_size="13sp",
            halign="left",
            size_hint_y=None,
            height=26,
        )
        lbl.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], None)))
        self.results_container.add_widget(lbl)

    def refresh_recommendations(self):
        self.results_container.clear_widgets()

        if not self.client_ingredients:
            self._add_empty_note(t.MSG_NO_INGREDIENTS_YET)
            return

        exact_recipes, extra_recipes_with_missing = self.get_recommendations_fn(self.client_ingredients)

        # Primero: hasta 3 recetas que solo lleven los ingredientes indicados
        self._add_section_header(t.LBL_EXACT_MATCHES)
        if exact_recipes:
            for recipe in exact_recipes[:3]:
                self.results_container.add_widget(
                    RecipeCard(recipe=recipe, exact_match=True, missing_ingredients=[])
                )
        else:
            self._add_empty_note(t.MSG_NO_EXACT_RECIPES)

        # Luego: hasta 2 recetas que lleven esos ingredientes y otros ingredientes adicionales
        self._add_section_header(t.LBL_EXTRA_MATCHES)
        if extra_recipes_with_missing:
            for recipe, missing in extra_recipes_with_missing[:2]:
                self.results_container.add_widget(
                    RecipeCard(recipe=recipe, exact_match=False, missing_ingredients=missing)
                )
        else:
            self._add_empty_note(t.MSG_NO_EXTRA_RECIPES)


class SuggestMealView(BoxLayout):
    """
    Vista 'Sugerir Comidas para la App':
    - Parte superior: título de la comida.
    - Lado izquierdo: lista de ingredientes que la comida lleva.
    - Lado derecho: adjuntar imagen de la comida (copiada a archivos del programa al sugerir).
    - Abajo del todo: espacio para los pasos de preparación y botón 'Sugerir comida' con confirmación.
    """

    def __init__(self, images_source_start_dir: str, save_image_fn, submit_suggestion_fn, **kwargs):
        super().__init__(orientation="vertical", spacing=10, **kwargs)
        self.images_source_start_dir = images_source_start_dir
        self.save_image_fn = save_image_fn
        self.submit_suggestion_fn = submit_suggestion_fn

        self.suggested_ingredients: list[str] = []
        self.selected_raw_image_path: Optional[str] = None

        # Parte superior: Título de la comida
        top_box = BoxLayout(orientation="vertical", size_hint_y=None, height=66, spacing=4)
        lbl_title = Label(text=t.LBL_MEAL_TITLE, bold=True, halign="left", size_hint_y=None, height=22)
        lbl_title.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], None)))
        self.inp_title = TextInput(hint_text=t.HINT_MEAL_TITLE, multiline=False, size_hint_y=None, height=38)
        top_box.add_widget(lbl_title)
        top_box.add_widget(self.inp_title)
        self.add_widget(top_box)

        # Zona central dividida: Izquierda = ingredientes, Derecha = imagen
        middle_box = BoxLayout(orientation="horizontal", spacing=12, size_hint_y=0.45)

        left_ing_box = BoxLayout(orientation="vertical", spacing=6)
        lbl_ing = Label(text=t.LBL_SUGGEST_INGREDIENTS, bold=True, halign="left", size_hint_y=None, height=24)
        lbl_ing.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], None)))
        left_ing_box.add_widget(lbl_ing)

        add_row = BoxLayout(orientation="horizontal", size_hint_y=None, height=38, spacing=6)
        self.inp_ing = TextInput(hint_text=t.HINT_NEW_INGREDIENT, multiline=False)
        self.inp_ing.bind(on_text_validate=lambda _: self._add_ing())
        btn_add_ing = Button(text=t.BTN_ADD_INGREDIENT, size_hint_x=None, width=125)
        btn_add_ing.bind(on_press=lambda _: self._add_ing())
        add_row.add_widget(self.inp_ing)
        add_row.add_widget(btn_add_ing)
        left_ing_box.add_widget(add_row)

        ing_scroll = ScrollView(do_scroll_x=False, do_scroll_y=True)
        self.ing_list = GridLayout(cols=1, size_hint_y=None, spacing=4)
        self.ing_list.bind(minimum_height=self.ing_list.setter("height"))
        ing_scroll.add_widget(self.ing_list)
        left_ing_box.add_widget(ing_scroll)

        right_img_box = BoxLayout(orientation="vertical", spacing=6)
        lbl_img = Label(text=t.LBL_MEAL_IMAGE, bold=True, halign="left", size_hint_y=None, height=24)
        lbl_img.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], None)))
        right_img_box.add_widget(lbl_img)

        self.preview_img = Image(source="", allow_stretch=True, keep_ratio=True)
        self.img_status_lbl = Label(text=t.LBL_NO_IMAGE_SELECTED, font_size="12sp", size_hint_y=None, height=22)
        btn_pick = Button(text=t.BTN_PICK_IMAGE, size_hint_y=None, height=38)
        btn_pick.bind(on_press=lambda _: self._open_picker())

        right_img_box.add_widget(self.preview_img)
        right_img_box.add_widget(self.img_status_lbl)
        right_img_box.add_widget(btn_pick)

        middle_box.add_widget(left_ing_box)
        middle_box.add_widget(right_img_box)
        self.add_widget(middle_box)

        # Abajo del todo: Pasos de preparación y botón Sugerir comida
        bottom_box = BoxLayout(orientation="vertical", spacing=6, size_hint_y=0.35)
        lbl_steps = Label(text=t.LBL_STEPS, bold=True, halign="left", size_hint_y=None, height=24)
        lbl_steps.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], None)))
        self.inp_steps = TextInput(hint_text=t.HINT_STEPS, multiline=True)
        bottom_box.add_widget(lbl_steps)
        bottom_box.add_widget(self.inp_steps)

        self.btn_submit = Button(text=t.BTN_SUGGEST_MEAL, size_hint_y=None, height=46)
        self.btn_submit.bind(on_press=lambda _: self._ask_confirmation())
        bottom_box.add_widget(self.btn_submit)

        self.add_widget(bottom_box)

    def _add_ing(self):
        raw = self.inp_ing.text.strip()
        if not raw:
            return
        for part in raw.split(","):
            token = part.strip()
            if token and token not in self.suggested_ingredients:
                self.suggested_ingredients.append(token)
        self.inp_ing.text = ""
        self._render_ing_list()

    def _remove_ing(self, ing: str):
        if ing in self.suggested_ingredients:
            self.suggested_ingredients.remove(ing)
        self._render_ing_list()

    def _render_ing_list(self):
        self.ing_list.clear_widgets()
        for ing in self.suggested_ingredients:
            row = BoxLayout(orientation="horizontal", size_hint_y=None, height=32, spacing=6)
            lbl = Label(text=ing, halign="left")
            lbl.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], None)))
            btn = Button(text=t.BTN_REMOVE, size_hint_x=None, width=75)
            btn.bind(on_press=lambda _, item=ing: self._remove_ing(item))
            row.add_widget(lbl)
            row.add_widget(btn)
            self.ing_list.add_widget(row)

    def _open_picker(self):
        ImagePickerPopup(
            start_dir=self.images_source_start_dir,
            on_select=self._on_image_picked,
        ).open()

    def _on_image_picked(self, path_str: str):
        self.selected_raw_image_path = path_str
        self.preview_img.source = path_str
        self.preview_img.reload()
        self.img_status_lbl.text = t.MSG_IMAGE_COPIED.format(name=Path(path_str).name)

    def _ask_confirmation(self):
        ConfirmPopup(
            title=t.CONFIRM_SUGGEST_TITLE,
            message=t.CONFIRM_SUGGEST_MSG,
            on_confirm=self._execute_submit,
        ).open()

    def _execute_submit(self):
        saved_img_path = ""
        if self.selected_raw_image_path:
            saved_img_path = self.save_image_fn(self.selected_raw_image_path)

        ok, msg = self.submit_suggestion_fn(
            title=self.inp_title.text,
            ingredients=list(self.suggested_ingredients),
            steps_raw=self.inp_steps.text,
            image_path=saved_img_path,
        )
        MessagePopup(title=t.APP_TITLE, message=msg).open()
        if ok:
            self.reset_form()

    def reset_form(self):
        self.inp_title.text = ""
        self.inp_ing.text = ""
        self.inp_steps.text = ""
        self.suggested_ingredients.clear()
        self.selected_raw_image_path = None
        self.preview_img.source = ""
        self.img_status_lbl.text = t.LBL_NO_IMAGE_SELECTED
        self._render_ing_list()


class AdminSuggestionsView(BoxLayout):
    """Bandeja del administrador para aceptar o denegar comidas sugeridas."""

    def __init__(self, get_pending_fn, approve_fn, reject_fn, **kwargs):
        super().__init__(orientation="vertical", spacing=10, **kwargs)
        self.get_pending_fn = get_pending_fn
        self.approve_fn = approve_fn
        self.reject_fn = reject_fn

        lbl = Label(text=t.TITLE_ADMIN_PANEL, font_size="18sp", bold=True, size_hint_y=None, height=34)
        self.add_widget(lbl)

        self.scroll = ScrollView(do_scroll_x=False, do_scroll_y=True)
        self.container = BoxLayout(orientation="vertical", size_hint_y=None, spacing=10, padding=4)
        self.container.bind(minimum_height=self.container.setter("height"))
        self.scroll.add_widget(self.container)
        self.add_widget(self.scroll)

    def refresh_list(self):
        self.container.clear_widgets()
        pending = self.get_pending_fn()

        if not pending:
            empty = Label(text=t.MSG_NO_SUGGESTIONS, size_hint_y=None, height=40)
            self.container.add_widget(empty)
            return

        for sug in pending:
            card = BoxLayout(orientation="horizontal", size_hint_y=None, height=150, padding=8, spacing=10)

            if sug.image_path and Path(sug.image_path).is_file():
                img_widget = Image(source=sug.image_path, size_hint_x=None, width=120, allow_stretch=True, keep_ratio=True)
            else:
                img_widget = Label(
                    text=t.LBL_TRANSPARENT_PLACEHOLDER,
                    color=(0, 0, 0, 0),
                    size_hint_x=None,
                    width=120,
                )

            details = BoxLayout(orientation="vertical", spacing=4)
            title_lbl = Label(text=f"{sug.title} (por {sug.suggested_by})", bold=True, halign="left", size_hint_y=None, height=24)
            title_lbl.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], None)))

            ing_lbl = Label(text=f"Ingredientes: {', '.join(sug.ingredients)}", font_size="12sp", halign="left", size_hint_y=None, height=22)
            ing_lbl.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], None)))

            steps_lbl = Label(text=f"Pasos: {' -> '.join(sug.steps)}", font_size="12sp", halign="left")
            steps_lbl.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], val[1])))

            details.add_widget(title_lbl)
            details.add_widget(ing_lbl)
            details.add_widget(steps_lbl)

            actions = BoxLayout(orientation="vertical", size_hint_x=None, width=115, spacing=8)
            btn_ok = Button(text=t.BTN_APPROVE)
            btn_no = Button(text=t.BTN_REJECT)
            btn_ok.bind(on_press=lambda _, sid=sug.suggestion_id: self._handle_approve(sid))
            btn_no.bind(on_press=lambda _, sid=sug.suggestion_id: self._handle_reject(sid))
            actions.add_widget(btn_ok)
            actions.add_widget(btn_no)

            card.add_widget(img_widget)
            card.add_widget(details)
            card.add_widget(actions)
            self.container.add_widget(card)

    def _handle_approve(self, suggestion_id: str):
        ok, msg = self.approve_fn(suggestion_id)
        MessagePopup(title=t.APP_TITLE, message=msg).open()
        if ok:
            self.refresh_list()

    def _handle_reject(self, suggestion_id: str):
        ok, msg = self.reject_fn(suggestion_id)
        MessagePopup(title=t.APP_TITLE, message=msg).open()
        if ok:
            self.refresh_list()


class HomeScreen(Screen):
    """Pantalla posterior al inicio de sesión según el rol del usuario."""

    def __init__(
        self,
        on_logout,
        get_recommendations_fn,
        images_source_start_dir: str,
        save_image_fn,
        submit_suggestion_fn,
        get_pending_suggestions_fn,
        approve_suggestion_fn,
        reject_suggestion_fn,
        **kwargs,
    ):
        super().__init__(**kwargs)
        self.on_logout = on_logout
        self.current_user: Optional[User] = None

        root = BoxLayout(orientation="vertical", padding=16, spacing=10)

        top_bar = BoxLayout(orientation="horizontal", size_hint_y=None, height=48, spacing=10)
        self.welcome_label = Label(text="", font_size="16sp", bold=True, halign="left")
        self.welcome_label.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], None)))

        self.btn_mode_cook = Button(text=t.BTN_MODE_COOK, size_hint_x=None, width=185)
        self.btn_mode_suggest = Button(text=t.BTN_MODE_SUGGEST, size_hint_x=None, width=215)
        logout_btn = Button(text=t.BTN_LOGOUT, size_hint_x=None, width=130)

        self.btn_mode_cook.bind(on_press=lambda _: self.show_client_view("cook"))
        self.btn_mode_suggest.bind(on_press=lambda _: self.show_client_view("suggest"))
        logout_btn.bind(on_press=lambda _: self.on_logout())

        top_bar.add_widget(self.welcome_label)
        top_bar.add_widget(self.btn_mode_cook)
        top_bar.add_widget(self.btn_mode_suggest)
        top_bar.add_widget(logout_btn)
        root.add_widget(top_bar)

        self.content_area = BoxLayout(orientation="vertical")
        root.add_widget(self.content_area)

        self.cook_view = WhatCanICookView(get_recommendations_fn=get_recommendations_fn)
        self.suggest_view = SuggestMealView(
            images_source_start_dir=images_source_start_dir,
            save_image_fn=save_image_fn,
            submit_suggestion_fn=submit_suggestion_fn,
        )
        self.admin_view = AdminSuggestionsView(
            get_pending_fn=get_pending_suggestions_fn,
            approve_fn=approve_suggestion_fn,
            reject_fn=reject_suggestion_fn,
        )

        self.add_widget(root)

    def set_user(self, user: User):
        self.current_user = user
        if user.role == "admin":
            self.welcome_label.text = t.MSG_WELCOME_ADMIN.format(username=user.username)
            self.btn_mode_cook.opacity = 0
            self.btn_mode_cook.disabled = True
            self.btn_mode_suggest.opacity = 0
            self.btn_mode_suggest.disabled = True
            self.content_area.clear_widgets()
            self.admin_view.refresh_list()
            self.content_area.add_widget(self.admin_view)
        else:
            self.welcome_label.text = t.MSG_WELCOME_CLIENT.format(username=user.username)
            self.btn_mode_cook.opacity = 1
            self.btn_mode_cook.disabled = False
            self.btn_mode_suggest.opacity = 1
            self.btn_mode_suggest.disabled = False
            self.show_client_view("cook")

    def show_client_view(self, view_name: str):
        self.content_area.clear_widgets()
        if view_name == "suggest":
            self.btn_mode_cook.disabled = False
            self.btn_mode_suggest.disabled = True
            self.content_area.add_widget(self.suggest_view)
        else:
            self.btn_mode_cook.disabled = True
            self.btn_mode_suggest.disabled = False
            self.cook_view.refresh_recommendations()
            self.content_area.add_widget(self.cook_view)