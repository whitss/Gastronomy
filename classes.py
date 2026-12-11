from pathlib import Path
from typing import Callable, Optional

from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.checkbox import CheckBox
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
        self.ingredients = ingredients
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
        self.ingredients = ingredients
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
    """
    Tarjeta de receta recomendada:
    - Permite agrandar/reducir su tamaño individual.
    - Al tocar la tarjeta (o el botón 'Ver receta') abre la pantalla de detalle de receta.
    """

    NORMAL_HEIGHT = 150
    EXPANDED_HEIGHT = 250

    def __init__(
        self,
        recipe: Recipe,
        exact_match: bool,
        missing_ingredients: list[str],
        on_select_recipe: Callable[[Recipe], None],
        **kwargs,
    ):
        super().__init__(
            orientation="horizontal",
            size_hint_y=None,
            height=self.NORMAL_HEIGHT,
            padding=8,
            spacing=10,
            **kwargs,
        )
        self.recipe = recipe
        self.on_select_recipe = on_select_recipe
        self.is_expanded = False

        has_valid_image = bool(recipe.image_path) and Path(recipe.image_path).is_file()
        if has_valid_image:
            self.media_widget = Image(
                source=recipe.image_path,
                size_hint_x=None,
                width=125,
                allow_stretch=True,
                keep_ratio=True,
            )
        else:
            self.media_widget = Label(
                text=t.LBL_TRANSPARENT_PLACEHOLDER,
                color=(0, 0, 0, 0),
                size_hint_x=None,
                width=125,
                halign="center",
                valign="middle",
            )

        info_box = BoxLayout(orientation="vertical", spacing=4)

        self.title_btn = Button(
            text=recipe.title,
            bold=True,
            font_size="15sp",
            halign="left",
            valign="middle",
            size_hint_y=None,
            height=30,
            background_color=(0.88, 0.80, 0.69, 1),
            color=(0.14, 0.11, 0.09, 1),
        )
        
        self.title_btn.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0] - 12, None)))
        self.title_btn.bind(on_press=lambda _: self.on_select_recipe(self.recipe))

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
        self.steps_lbl = Label(
            text=f"{extra_text}Pasos: {steps_summary}",
            font_size="12sp",
            halign="left",
            valign="top",
        )
        self.steps_lbl.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], val[1])))

        info_box.add_widget(self.title_btn)
        info_box.add_widget(ing_lbl)
        info_box.add_widget(self.steps_lbl)

        actions_col = BoxLayout(orientation="vertical", size_hint_x=None, width=105, spacing=6)
        self.btn_expand = Button(text=t.BTN_EXPAND_CARD, size_hint_y=None, height=36)
        self.btn_expand.bind(on_press=lambda _: self.toggle_expand())

        btn_open = Button(text=t.BTN_OPEN_RECIPE, size_hint_y=None, height=36)
        btn_open.bind(on_press=lambda _: self.on_select_recipe(self.recipe))

        actions_col.add_widget(self.btn_expand)
        actions_col.add_widget(btn_open)

        self.add_widget(self.media_widget)
        self.add_widget(info_box)
        self.add_widget(actions_col)

    def toggle_expand(self):
        self.set_expanded(not self.is_expanded)

    def set_expanded(self, expanded: bool):
        self.is_expanded = expanded
        self.height = self.EXPANDED_HEIGHT if expanded else self.NORMAL_HEIGHT
        self.media_widget.width = 180 if expanded else 125
        self.btn_expand.text = t.BTN_COLLAPSE_CARD if expanded else t.BTN_EXPAND_CARD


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
    - Permite agrandar los espacios de recetas con los mismos ingredientes y con ingredientes similares.
    - Al tocar una receta abre su detalle en una pantalla con distribución tipo sugerir comida.
    """

    def __init__(self, get_recommendations_fn, on_open_recipe: Callable[[Recipe], None], **kwargs):
        super().__init__(orientation="horizontal", spacing=14, **kwargs)
        self.get_recommendations_fn = get_recommendations_fn
        self.on_open_recipe = on_open_recipe
        self.client_ingredients: list[str] = []

        self.exact_section_enlarged = False
        self.extra_section_enlarged = False
        self.exact_cards: list[RecipeCard] = []
        self.extra_cards: list[RecipeCard] = []

        # Panel izquierdo: Recomendaciones en tiempo real (3 exactas + 2 con extras)
        left_panel = BoxLayout(orientation="vertical", size_hint_x=0.64, spacing=8)
        top_controls = BoxLayout(orientation="horizontal", size_hint_y=None, height=36, spacing=8)
        left_title = Label(text=t.TITLE_WHAT_CAN_I_COOK, font_size="20sp", bold=True, halign="left")
        left_title.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], None)))

        self.btn_enlarge_exact = Button(text=t.BTN_EXPAND_EXACT, size_hint_x=None, width=155)
        self.btn_enlarge_extra = Button(text=t.BTN_EXPAND_EXTRA, size_hint_x=None, width=155)
        self.btn_enlarge_exact.bind(on_press=lambda _: self._toggle_exact_section())
        self.btn_enlarge_extra.bind(on_press=lambda _: self._toggle_extra_section())

        top_controls.add_widget(left_title)
        top_controls.add_widget(self.btn_enlarge_exact)
        top_controls.add_widget(self.btn_enlarge_extra)
        left_panel.add_widget(top_controls)

        self.results_scroll = ScrollView(do_scroll_x=False, do_scroll_y=True)
        self.results_container = BoxLayout(orientation="vertical", size_hint_y=None, spacing=10, padding=4)
        self.results_container.bind(minimum_height=self.results_container.setter("height"))
        self.results_scroll.add_widget(self.results_container)
        left_panel.add_widget(self.results_scroll)

        # Panel derecho: Entrada de infinitos ingredientes por el cliente
        right_panel = BoxLayout(orientation="vertical", size_hint_x=0.36, spacing=8)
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

    def _toggle_exact_section(self):
        self.exact_section_enlarged = not self.exact_section_enlarged
        for card in self.exact_cards:
            card.set_expanded(self.exact_section_enlarged)

    def _toggle_extra_section(self):
        self.extra_section_enlarged = not self.extra_section_enlarged
        for card in self.extra_cards:
            card.set_expanded(self.extra_section_enlarged)

    def add_ingredient(self):
        raw = self.inp_ingredient.text.strip()
        if not raw:
            return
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
        self.exact_cards.clear()
        self.extra_cards.clear()

        if not self.client_ingredients:
            self._add_empty_note(t.MSG_NO_INGREDIENTS_YET)
            return

        exact_recipes, extra_recipes_with_missing = self.get_recommendations_fn(self.client_ingredients)

        # Primero: hasta 3 recetas que solo lleven los ingredientes indicados
        self._add_section_header(t.LBL_EXACT_MATCHES)
        if exact_recipes:
            for recipe in exact_recipes[:3]:
                card = RecipeCard(
                    recipe=recipe,
                    exact_match=True,
                    missing_ingredients=[],
                    on_select_recipe=self.on_open_recipe,
                )
                if self.exact_section_enlarged:
                    card.set_expanded(True)
                self.exact_cards.append(card)
                self.results_container.add_widget(card)
        else:
            self._add_empty_note(t.MSG_NO_EXACT_RECIPES)

        # Luego: hasta 2 recetas que lleven esos ingredientes y otros ingredientes adicionales
        self._add_section_header(t.LBL_EXTRA_MATCHES)
        if extra_recipes_with_missing:
            for recipe, missing in extra_recipes_with_missing[:2]:
                card = RecipeCard(
                    recipe=recipe,
                    exact_match=False,
                    missing_ingredients=missing,
                    on_select_recipe=self.on_open_recipe,
                )
                if self.extra_section_enlarged:
                    card.set_expanded(True)
                self.extra_cards.append(card)
                self.results_container.add_widget(card)
        else:
            self._add_empty_note(t.MSG_NO_EXTRA_RECIPES)


class RecipeDetailScreen(Screen):
    """
    Pantalla de detalle de receta con distribución similar a 'Sugerir Comidas':
    - Superior: título de la comida.
    - Centro izquierda: lista de ingredientes.
    - Centro derecha: imagen (o texto transparente si no tiene imagen).
    - Inferior: pasos para preparar la comida y botón Volver.
    """

    def __init__(self, on_back: Callable[[], None], **kwargs):
        super().__init__(**kwargs)
        self.on_back = on_back

        root = BoxLayout(orientation="vertical", padding=16, spacing=10)

        # Parte superior: Título
        top_box = BoxLayout(orientation="vertical", size_hint_y=None, height=62, spacing=4)
        lbl_header = Label(text=t.TITLE_RECIPE_DETAIL, font_size="14sp", halign="left", size_hint_y=None, height=20)
        lbl_header.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], None)))
        self.title_lbl = Label(text="", font_size="22sp", bold=True, halign="left", size_hint_y=None, height=36)
        self.title_lbl.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], None)))
        top_box.add_widget(lbl_header)
        top_box.add_widget(self.title_lbl)
        root.add_widget(top_box)

        # Zona central: Izquierda = ingredientes, Derecha = imagen
        middle_box = BoxLayout(orientation="horizontal", spacing=14, size_hint_y=0.48)

        left_box = BoxLayout(orientation="vertical", spacing=6)
        lbl_ing = Label(text=t.LBL_SUGGEST_INGREDIENTS, bold=True, halign="left", size_hint_y=None, height=26)
        lbl_ing.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], None)))
        left_box.add_widget(lbl_ing)

        ing_scroll = ScrollView(do_scroll_x=False, do_scroll_y=True)
        self.ing_container = GridLayout(cols=1, size_hint_y=None, spacing=6)
        self.ing_container.bind(minimum_height=self.ing_container.setter("height"))
        ing_scroll.add_widget(self.ing_container)
        left_box.add_widget(ing_scroll)

        self.right_box = BoxLayout(orientation="vertical", spacing=6)
        lbl_img = Label(text=t.LBL_MEAL_IMAGE, bold=True, halign="left", size_hint_y=None, height=26)
        lbl_img.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], None)))
        self.right_box.add_widget(lbl_img)

        self.media_holder = BoxLayout(orientation="vertical")
        self.right_box.add_widget(self.media_holder)

        middle_box.add_widget(left_box)
        middle_box.add_widget(self.right_box)
        root.add_widget(middle_box)

        # Inferior: Pasos de preparación y botón Volver
        bottom_box = BoxLayout(orientation="vertical", spacing=6, size_hint_y=0.36)
        lbl_steps = Label(text=t.LBL_STEPS, bold=True, halign="left", size_hint_y=None, height=26)
        lbl_steps.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], None)))
        bottom_box.add_widget(lbl_steps)

        steps_scroll = ScrollView(do_scroll_x=False, do_scroll_y=True)
        self.steps_lbl = Label(text="", font_size="14sp", halign="left", valign="top", size_hint_y=None)
        self.steps_lbl.bind(texture_size=lambda inst, val: setattr(inst, "height", max(val[1], 40)))
        self.steps_lbl.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], None)))
        steps_scroll.add_widget(self.steps_lbl)
        bottom_box.add_widget(steps_scroll)

        btn_back = Button(text=t.BTN_BACK, size_hint_y=None, height=46)
        btn_back.bind(on_press=lambda _: self.on_back())
        bottom_box.add_widget(btn_back)

        root.add_widget(bottom_box)
        self.add_widget(root)

    def set_recipe(self, recipe: Recipe):
        self.title_lbl.text = recipe.title

        self.ing_container.clear_widgets()
        for ing in recipe.ingredients:
            item = Label(text=f"• {ing}", font_size="14sp", halign="left", size_hint_y=None, height=28)
            item.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], None)))
            self.ing_container.add_widget(item)

        self.media_holder.clear_widgets()
        if recipe.image_path and Path(recipe.image_path).is_file():
            self.media_holder.add_widget(
                Image(source=recipe.image_path, allow_stretch=True, keep_ratio=True)
            )
        else:
            self.media_holder.add_widget(
                Label(
                    text=t.LBL_TRANSPARENT_PLACEHOLDER,
                    color=(0, 0, 0, 0),
                    halign="center",
                    valign="middle",
                )
            )

        formatted_steps = "\n".join(f"{idx + 1}. {step}" for idx, step in enumerate(recipe.steps))
        self.steps_lbl.text = formatted_steps


class SuggestMealView(BoxLayout):
    """
    Vista 'Sugerir Comidas para la App':
    - Parte superior: título de la comida.
    - Lado izquierdo: lista de ingredientes que la comida lleva.
    - Lado derecho: adjuntar imagen de la comida.
    - Abajo del todo: pasos de preparación y botón 'Sugerir comida' con confirmación.
    """

    def __init__(self, images_source_start_dir: str, save_image_fn, submit_suggestion_fn, **kwargs):
        super().__init__(orientation="vertical", spacing=10, **kwargs)
        self.images_source_start_dir = images_source_start_dir
        self.save_image_fn = save_image_fn
        self.submit_suggestion_fn = submit_suggestion_fn

        self.suggested_ingredients: list[str] = []
        self.selected_raw_image_path: Optional[str] = None

        top_box = BoxLayout(orientation="vertical", size_hint_y=None, height=66, spacing=4)
        lbl_title = Label(text=t.LBL_MEAL_TITLE, bold=True, halign="left", size_hint_y=None, height=22)
        lbl_title.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], None)))
        self.inp_title = TextInput(hint_text=t.HINT_MEAL_TITLE, multiline=False, size_hint_y=None, height=38)
        top_box.add_widget(lbl_title)
        top_box.add_widget(self.inp_title)
        self.add_widget(top_box)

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
            title_lbl = Label(
                text=f"{sug.title} (por {sug.suggested_by})",
                bold=True,
                halign="left",
                size_hint_y=None,
                height=24,
            )
            title_lbl.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], None)))

            ing_lbl = Label(
                text=f"Ingredientes: {', '.join(sug.ingredients)}",
                font_size="12sp",
                halign="left",
                size_hint_y=None,
                height=22,
            )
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


class AccountSettingsScreen(Screen):
    """
    Pantalla nueva dedicada a configurar la cuenta:
    - Cambiar contraseña
    - Cambiar nombre de usuario (verifica si ya existe)
    - Cambiar correo vinculado
    - Mantener sesión iniciada
    - Cerrar sesión
    """

    def __init__(
        self,
        on_back: Callable[[], None],
        on_logout: Callable[[], None],
        update_username_fn: Callable[[str], tuple[bool, str, Optional[User]]],
        update_email_fn: Callable[[str], tuple[bool, str, Optional[User]]],
        update_password_fn: Callable[[str, str, str], tuple[bool, str]],
        set_keep_session_fn: Callable[[bool], tuple[bool, str]],
        **kwargs,
    ):
        super().__init__(**kwargs)
        self.on_back = on_back
        self.on_logout = on_logout
        self.update_username_fn = update_username_fn
        self.update_email_fn = update_email_fn
        self.update_password_fn = update_password_fn
        self.set_keep_session_fn = set_keep_session_fn
        self.current_user: Optional[User] = None
        self._syncing_checkbox = False

        root = BoxLayout(orientation="vertical", padding=20, spacing=12)

        top_bar = BoxLayout(orientation="horizontal", size_hint_y=None, height=44, spacing=10)
        title = Label(text=t.TITLE_ACCOUNT_SETTINGS, font_size="22sp", bold=True, halign="left")
        title.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], None)))
        btn_back = Button(text=t.BTN_BACK, size_hint_x=None, width=120)
        btn_back.bind(on_press=lambda _: self.on_back())
        top_bar.add_widget(title)
        top_bar.add_widget(btn_back)
        root.add_widget(top_bar)

        self.info_lbl = Label(text="", font_size="14sp", halign="left", size_hint_y=None, height=26)
        self.info_lbl.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], None)))
        root.add_widget(self.info_lbl)

        scroll = ScrollView(do_scroll_x=False, do_scroll_y=True)
        body = BoxLayout(orientation="vertical", size_hint_y=None, spacing=14, padding=4)
        body.bind(minimum_height=body.setter("height"))

        # 1. Cambiar nombre de usuario
        user_box = BoxLayout(orientation="vertical", size_hint_y=None, height=78, spacing=4)
        lbl_u = Label(text=t.LBL_USERNAME, bold=True, halign="left", size_hint_y=None, height=22)
        lbl_u.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], None)))
        user_row = BoxLayout(orientation="horizontal", size_hint_y=None, height=42, spacing=8)
        self.inp_username = TextInput(hint_text=t.HINT_USERNAME, multiline=False)
        btn_save_u = Button(text=t.BTN_SAVE_USERNAME, size_hint_x=None, width=160)
        btn_save_u.bind(on_press=lambda _: self._handle_save_username())
        user_row.add_widget(self.inp_username)
        user_row.add_widget(btn_save_u)
        user_box.add_widget(lbl_u)
        user_box.add_widget(user_row)
        body.add_widget(user_box)

        # 2. Cambiar correo electrónico
        email_box = BoxLayout(orientation="vertical", size_hint_y=None, height=78, spacing=4)
        lbl_e = Label(text=t.LBL_EMAIL, bold=True, halign="left", size_hint_y=None, height=22)
        lbl_e.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], None)))
        email_row = BoxLayout(orientation="horizontal", size_hint_y=None, height=42, spacing=8)
        self.inp_email = TextInput(hint_text=t.HINT_EMAIL, multiline=False)
        btn_save_e = Button(text=t.BTN_SAVE_EMAIL, size_hint_x=None, width=160)
        btn_save_e.bind(on_press=lambda _: self._handle_save_email())
        email_row.add_widget(self.inp_email)
        email_row.add_widget(btn_save_e)
        email_box.add_widget(lbl_e)
        email_box.add_widget(email_row)
        body.add_widget(email_box)

        # 3. Cambiar contraseña
        pw_box = BoxLayout(orientation="vertical", size_hint_y=None, height=188, spacing=6)
        lbl_p = Label(text=t.BTN_SAVE_PASSWORD, bold=True, halign="left", size_hint_y=None, height=22)
        lbl_p.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], None)))
        self.inp_cur_pw = TextInput(hint_text=t.HINT_CURRENT_PASSWORD, password=True, multiline=False, size_hint_y=None, height=38)
        self.inp_new_pw = TextInput(hint_text=t.HINT_NEW_PASSWORD, password=True, multiline=False, size_hint_y=None, height=38)
        self.inp_conf_pw = TextInput(hint_text=t.HINT_CONFIRM_NEW_PASSWORD, password=True, multiline=False, size_hint_y=None, height=38)
        btn_save_p = Button(text=t.BTN_SAVE_PASSWORD, size_hint_y=None, height=42)
        btn_save_p.bind(on_press=lambda _: self._handle_save_password())
        pw_box.add_widget(lbl_p)
        pw_box.add_widget(self.inp_cur_pw)
        pw_box.add_widget(self.inp_new_pw)
        pw_box.add_widget(self.inp_conf_pw)
        pw_box.add_widget(btn_save_p)
        body.add_widget(pw_box)

        # 4. Mantener sesión iniciada
        keep_row = BoxLayout(orientation="horizontal", size_hint_y=None, height=42, spacing=8)
        self.chk_keep_session = CheckBox(size_hint_x=None, width=40)
        self.chk_keep_session.bind(active=self._on_keep_session_toggle)
        lbl_keep = Label(text=t.LBL_KEEP_SESSION, halign="left")
        lbl_keep.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], None)))
        keep_row.add_widget(self.chk_keep_session)
        keep_row.add_widget(lbl_keep)
        body.add_widget(keep_row)

        # 5. Cerrar sesión
        btn_logout = Button(text=t.BTN_LOGOUT, size_hint_y=None, height=46)
        btn_logout.bind(on_press=lambda _: self.on_logout())
        body.add_widget(btn_logout)

        scroll.add_widget(body)
        root.add_widget(scroll)
        self.add_widget(root)

    def load_user_state(self, user: User, keep_session_active: bool):
        self.current_user = user
        self.info_lbl.text = t.LBL_CURRENT_ACCOUNT_INFO.format(
            username=user.username,
            email=user.email,
            role=user.role,
        )
        self.inp_username.text = user.username
        self.inp_email.text = user.email
        self.inp_cur_pw.text = ""
        self.inp_new_pw.text = ""
        self.inp_conf_pw.text = ""

        self._syncing_checkbox = True
        self.chk_keep_session.active = keep_session_active
        self._syncing_checkbox = False

    def _handle_save_username(self):
        ok, msg, updated = self.update_username_fn(self.inp_username.text)
        MessagePopup(title=t.APP_TITLE, message=msg).open()
        if ok and updated:
            self.load_user_state(updated, self.chk_keep_session.active)

    def _handle_save_email(self):
        ok, msg, updated = self.update_email_fn(self.inp_email.text)
        MessagePopup(title=t.APP_TITLE, message=msg).open()
        if ok and updated:
            self.load_user_state(updated, self.chk_keep_session.active)

    def _handle_save_password(self):
        ok, msg = self.update_password_fn(
            self.inp_cur_pw.text,
            self.inp_new_pw.text,
            self.inp_conf_pw.text,
        )
        MessagePopup(title=t.APP_TITLE, message=msg).open()
        if ok:
            self.inp_cur_pw.text = ""
            self.inp_new_pw.text = ""
            self.inp_conf_pw.text = ""

    def _on_keep_session_toggle(self, _instance, value: bool):
        if self._syncing_checkbox:
            return
        ok, msg = self.set_keep_session_fn(value)
        if not ok:
            MessagePopup(title=t.APP_TITLE, message=msg).open()


class HomeScreen(Screen):
    """
    Pantalla principal tras iniciar sesión:
    - El botón 'Configurar cuenta' reemplaza al botón 'Cerrar sesión' en la barra superior.
    - Los administradores pueden cambiar a vista de cliente y volver a la vista de admin.
    """

    def __init__(
        self,
        on_open_settings: Callable[[], None],
        on_open_recipe: Callable[[Recipe], None],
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
        self.on_open_settings = on_open_settings
        self.current_user: Optional[User] = None
        self.active_role_view: str = "client"  # "admin" o "client"

        root = BoxLayout(orientation="vertical", padding=16, spacing=10)

        top_bar = BoxLayout(orientation="horizontal", size_hint_y=None, height=48, spacing=8)
        self.welcome_label = Label(text="", font_size="15sp", bold=True, halign="left")
        self.welcome_label.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], None)))

        self.btn_mode_cook = Button(text=t.BTN_MODE_COOK, size_hint_x=None, width=170)
        self.btn_mode_suggest = Button(text=t.BTN_MODE_SUGGEST, size_hint_x=None, width=195)
        self.btn_switch_role_view = Button(text=t.BTN_SWITCH_TO_CLIENT, size_hint_x=None, width=185)
        self.btn_account_settings = Button(text=t.BTN_ACCOUNT_SETTINGS, size_hint_x=None, width=155)

        self.btn_mode_cook.bind(on_press=lambda _: self.show_client_subview("cook"))
        self.btn_mode_suggest.bind(on_press=lambda _: self.show_client_subview("suggest"))
        self.btn_switch_role_view.bind(on_press=lambda _: self.toggle_admin_client_view())
        self.btn_account_settings.bind(on_press=lambda _: self.on_open_settings())

        top_bar.add_widget(self.welcome_label)
        top_bar.add_widget(self.btn_mode_cook)
        top_bar.add_widget(self.btn_mode_suggest)
        top_bar.add_widget(self.btn_switch_role_view)
        top_bar.add_widget(self.btn_account_settings)
        root.add_widget(top_bar)

        self.content_area = BoxLayout(orientation="vertical")
        root.add_widget(self.content_area)

        self.cook_view = WhatCanICookView(
            get_recommendations_fn=get_recommendations_fn,
            on_open_recipe=on_open_recipe,
        )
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

    def _set_btn_visible(self, btn: Button, visible: bool):
        btn.opacity = 1 if visible else 0
        btn.disabled = not visible

    def set_user(self, user: User):
        self.current_user = user
        if user.role == "admin":
            self.welcome_label.text = t.MSG_WELCOME_ADMIN.format(username=user.username)
            self._set_btn_visible(self.btn_switch_role_view, True)
            self.show_admin_view()
        else:
            self.welcome_label.text = t.MSG_WELCOME_CLIENT.format(username=user.username)
            self._set_btn_visible(self.btn_switch_role_view, False)
            self.active_role_view = "client"
            self._set_btn_visible(self.btn_mode_cook, True)
            self._set_btn_visible(self.btn_mode_suggest, True)
            self.show_client_subview("cook")

    def toggle_admin_client_view(self):
        if not self.current_user or self.current_user.role != "admin":
            return
        if self.active_role_view == "admin":
            self.active_role_view = "client"
            self.btn_switch_role_view.text = t.BTN_SWITCH_TO_ADMIN
            self._set_btn_visible(self.btn_mode_cook, True)
            self._set_btn_visible(self.btn_mode_suggest, True)
            self.show_client_subview("cook")
        else:
            self.show_admin_view()

    def show_admin_view(self):
        self.active_role_view = "admin"
        self.btn_switch_role_view.text = t.BTN_SWITCH_TO_CLIENT
        self._set_btn_visible(self.btn_mode_cook, False)
        self._set_btn_visible(self.btn_mode_suggest, False)
        self.content_area.clear_widgets()
        self.admin_view.refresh_list()
        self.content_area.add_widget(self.admin_view)

    def show_client_subview(self, view_name: str):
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