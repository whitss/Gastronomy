import hashlib
import json
import re
import shutil
import unicodedata
import uuid
from pathlib import Path
from typing import Optional

from classes import MealSuggestion, Recipe, User
import texts as t

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
USERS_FILE = DATA_DIR / "users.json"
RECIPES_FILE = DATA_DIR / "recipes.json"
SUGGESTIONS_FILE = DATA_DIR / "suggestions.json"
SESSION_FILE = DATA_DIR / "session.json"
SUGGESTIONS_IMAGES_DIR = DATA_DIR / "images" / "suggestions"

DEFAULT_ADMIN_HASH = hashlib.sha256("admin123".encode("utf-8")).hexdigest()


def normalize_ingredient(text: str) -> str:
    """
    Convierte un ingrediente a minúsculas, elimina acentos/diacríticos
    y quita caracteres especiales dejando letras, números y espacios simples.
    """
    decomposed = unicodedata.normalize("NFKD", text.strip().lower())
    without_accents = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    cleaned = re.sub(r"[^a-z0-9\s]", " ", without_accents)
    return re.sub(r"\s+", " ", cleaned).strip()


def hash_password(password: str) -> str:
    """Genera un hash SHA-256 de la contraseña."""
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def ensure_users_file() -> Path:
    """Crea data/users.json con un admin por defecto si aún no existe."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not USERS_FILE.exists():
        initial_data = {
            "users": [
                {
                    "username": "admin",
                    "email": "admin@gastronomy.app",
                    "password_hash": DEFAULT_ADMIN_HASH,
                    "role": "admin",
                }
            ]
        }
        USERS_FILE.write_text(json.dumps(initial_data, indent=2, ensure_ascii=False), encoding="utf-8")
    return USERS_FILE


def load_users() -> list[User]:
    """Carga todos los usuarios desde data/users.json."""
    path = ensure_users_file()
    raw = json.loads(path.read_text(encoding="utf-8"))
    return [User.from_dict(item) for item in raw.get("users", [])]


def save_users(users: list[User]) -> None:
    """Guarda la lista completa de usuarios en data/users.json."""
    path = ensure_users_file()
    payload = {"users": [u.to_dict() for u in users]}
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")


def is_valid_email(email: str) -> bool:
    """Valida el formato básico de correo electrónico."""
    return bool(re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email.strip()))


def register_client(username: str, email: str, password: str, confirm_password: str) -> tuple[bool, str]:
    """Valida y registra un nuevo usuario con rol 'client'."""
    username = username.strip()
    email = email.strip().lower()

    if not username or not email or not password or not confirm_password:
        return False, t.MSG_EMPTY_FIELDS

    if not is_valid_email(email):
        return False, t.MSG_INVALID_EMAIL

    if len(password) < 6:
        return False, t.MSG_SHORT_PASSWORD

    if password != confirm_password:
        return False, t.MSG_PASSWORD_MISMATCH

    users = load_users()
    if any(u.username.lower() == username.lower() or u.email.lower() == email for u in users):
        return False, t.MSG_USER_EXISTS

    new_user = User(
        username=username,
        email=email,
        password_hash=hash_password(password),
        role="client",
    )
    users.append(new_user)
    save_users(users)
    return True, t.MSG_SIGNUP_SUCCESS


def authenticate_user(identifier: str, password: str, expected_role: str) -> tuple[bool, str, Optional[User]]:
    """Verifica usuario/correo, contraseña y rol ('client' o 'admin')."""
    identifier = identifier.strip().lower()

    if not identifier or not password:
        return False, t.MSG_EMPTY_FIELDS, None

    pw_hash = hash_password(password)
    users = load_users()

    matched = next(
        (
            u
            for u in users
            if (u.username.lower() == identifier or u.email.lower() == identifier)
            and u.password_hash == pw_hash
        ),
        None,
    )

    if not matched:
        return False, t.MSG_INVALID_CREDENTIALS, None

    if matched.role != expected_role:
        if expected_role == "admin":
            return False, t.MSG_ADMIN_ONLY, None
        return False, t.MSG_INVALID_CREDENTIALS, None

    return True, "", matched


def ensure_session_file() -> Path:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not SESSION_FILE.exists():
        SESSION_FILE.write_text(
            json.dumps({"keep_session": False, "username": None}, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
    return SESSION_FILE


def load_session_config() -> dict:
    path = ensure_session_file()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return {
            "keep_session": bool(data.get("keep_session", False)),
            "username": data.get("username"),
        }
    except (json.JSONDecodeError, OSError):
        return {"keep_session": False, "username": None}


def save_session_config(keep_session: bool, username: Optional[str]) -> None:
    path = ensure_session_file()
    payload = {
        "keep_session": bool(keep_session),
        "username": username if keep_session else None,
    }
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")


def get_persisted_user() -> Optional[User]:
    """Devuelve el usuario si 'Mantener la sesión iniciada' está activo."""
    cfg = load_session_config()
    if not cfg["keep_session"] or not cfg["username"]:
        return None
    target_name = str(cfg["username"]).strip().lower()
    return next((u for u in load_users() if u.username.lower() == target_name), None)


def update_user_username(current_username: str, new_username: str) -> tuple[bool, str, Optional[User]]:
    """Cambia el usuario si no existe otro usuario con ese nombre."""
    clean_new = new_username.strip()
    if not clean_new:
        return False, t.MSG_EMPTY_FIELDS, None

    users = load_users()
    current_user = next((u for u in users if u.username == current_username), None)
    if not current_user:
        return False, t.MSG_INVALID_CREDENTIALS, None

    # Busca si ya existe otro usuario con ese nombre
    already_taken = any(
        u.username.lower() == clean_new.lower() and u.username.lower() != current_user.username.lower()
        for u in users
    )
    if already_taken:
        return False, t.MSG_USERNAME_TAKEN, None

    old_name = current_user.username
    current_user.username = clean_new
    save_users(users)

    cfg = load_session_config()
    if cfg["keep_session"] and cfg["username"] and str(cfg["username"]).lower() == old_name.lower():
        save_session_config(True, current_user.username)

    return True, t.MSG_USERNAME_UPDATED, current_user


def update_user_email(current_username: str, new_email: str) -> tuple[bool, str, Optional[User]]:
    """Cambia el correo electrónico vinculado a la cuenta."""
    clean_email = new_email.strip().lower()
    if not clean_email:
        return False, t.MSG_EMPTY_FIELDS, None
    if not is_valid_email(clean_email):
        return False, t.MSG_INVALID_EMAIL, None

    users = load_users()
    current_user = next((u for u in users if u.username == current_username), None)
    if not current_user:
        return False, t.MSG_INVALID_CREDENTIALS, None

    email_taken = any(
        u.email.lower() == clean_email and u.username.lower() != current_user.username.lower()
        for u in users
    )
    if email_taken:
        return False, t.MSG_USER_EXISTS, None

    current_user.email = clean_email
    save_users(users)
    return True, t.MSG_EMAIL_UPDATED, current_user


def update_user_password(
    current_username: str,
    current_password: str,
    new_password: str,
    confirm_new_password: str,
) -> tuple[bool, str]:
    """Valida la contraseña actual y actualiza el hash de contraseña."""
    if not current_password or not new_password or not confirm_new_password:
        return False, t.MSG_EMPTY_FIELDS

    if len(new_password) < 6:
        return False, t.MSG_SHORT_PASSWORD

    if new_password != confirm_new_password:
        return False, t.MSG_PASSWORD_MISMATCH

    users = load_users()
    current_user = next((u for u in users if u.username == current_username), None)
    if not current_user:
        return False, t.MSG_INVALID_CREDENTIALS

    if current_user.password_hash != hash_password(current_password):
        return False, t.MSG_WRONG_CURRENT_PASSWORD

    current_user.password_hash = hash_password(new_password)
    save_users(users)
    return True, t.MSG_PASSWORD_UPDATED


def ensure_recipes_file() -> Path:
    """Crea data/recipes.json con recetas base si aún no existe."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not RECIPES_FILE.exists():
        default_recipes = {
            "recipes": [
                {
                    "id": "rec-1",
                    "title": "Huevos revueltos con tomate",
                    "ingredients": ["huevo", "tomate", "sal"],
                    "steps": [
                        "Pica el tomate en cubos pequeños.",
                        "Bate los huevos con una pizca de sal.",
                        "Sofríe el tomate, agrega los huevos y revuelve hasta cuajar.",
                    ],
                    "image_path": "",
                },
                {
                    "id": "rec-2",
                    "title": "Ensalada fresca de aguacate y cebolla",
                    "ingredients": ["aguacate", "cebolla", "limon", "sal"],
                    "steps": [
                        "Corta el aguacate en cubos y la cebolla en juliana fina.",
                        "Mezcla con jugo de limón y sal al gusto.",
                    ],
                    "image_path": "",
                },
                {
                    "id": "rec-3",
                    "title": "Ajo y aceite de oliva con pasta",
                    "ingredients": ["pasta", "ajo", "aceite de oliva", "sal"],
                    "steps": [
                        "Hierve la pasta en agua con sal hasta que esté al dente.",
                        "Dora el ajo laminado en aceite de oliva y mezcla con la pasta.",
                    ],
                    "image_path": "",
                },
                {
                    "id": "rec-4",
                    "title": "Pollo salteado con ajo y pimenton",
                    "ingredients": ["pollo", "ajo", "pimenton", "cebolla", "sal"],
                    "steps": [
                        "Corta el pollo en tiras y sazona con sal.",
                        "Saltea cebolla, ajo y pimentón; incorpora el pollo hasta dorar.",
                    ],
                    "image_path": "",
                },
                {
                    "id": "rec-5",
                    "title": "Arroz con huevo y platano",
                    "ingredients": ["arroz", "huevo", "platano", "aceite"],
                    "steps": [
                        "Prepara el arroz cocido y fríe el plátano en rodajas.",
                        "Fríe el huevo y sirve junto al arroz y el plátano.",
                    ],
                    "image_path": "",
                },
            ]
        }
        RECIPES_FILE.write_text(json.dumps(default_recipes, indent=2, ensure_ascii=False), encoding="utf-8")
    return RECIPES_FILE


def load_recipes() -> list[Recipe]:
    """Carga las recetas aprobadas desde data/recipes.json."""
    path = ensure_recipes_file()
    raw = json.loads(path.read_text(encoding="utf-8"))
    recipes: list[Recipe] = []
    for item in raw.get("recipes", []):
        rec = Recipe.from_dict(item)
        rec.ingredients = [normalize_ingredient(i) for i in rec.ingredients if normalize_ingredient(i)]
        recipes.append(rec)
    return recipes


def save_recipes(recipes: list[Recipe]) -> None:
    """Guarda las recetas en data/recipes.json."""
    path = ensure_recipes_file()
    payload = {"recipes": [r.to_dict() for r in recipes]}
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")


def get_recipe_recommendations(raw_ingredients: list[str]) -> tuple[list[Recipe], list[tuple[Recipe, list[str]]]]:
    """
    Retorna:
    1) Hasta 3 recetas cuyos ingredientes estén cubiertos en su totalidad por los del cliente.
    2) Hasta 2 recetas que utilicen al menos un ingrediente del cliente y requieran otros adicionales.
    """
    user_set = {normalize_ingredient(i) for i in raw_ingredients if normalize_ingredient(i)}
    if not user_set:
        return [], []

    recipes = load_recipes()
    exact_matches: list[Recipe] = []
    extra_candidates: list[tuple[int, int, Recipe, list[str]]] = []

    for rec in recipes:
        rec_set = set(rec.ingredients)
        if not rec_set:
            continue

        if rec_set.issubset(user_set):
            exact_matches.append(rec)
        else:
            overlap = len(rec_set.intersection(user_set))
            if overlap > 0:
                missing = [ing for ing in rec.ingredients if ing not in user_set]
                extra_candidates.append((-overlap, len(missing), rec, missing))

    extra_candidates.sort(key=lambda item: (item[0], item[1], item[2].title.lower()))
    extra_matches = [(rec, missing) for _, _, rec, missing in extra_candidates[:2]]

    return exact_matches[:3], extra_matches


def ensure_suggestions_file() -> Path:
    """Crea data/suggestions.json y la carpeta de imágenes si no existen."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    SUGGESTIONS_IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    if not SUGGESTIONS_FILE.exists():
        SUGGESTIONS_FILE.write_text(json.dumps({"suggestions": []}, indent=2, ensure_ascii=False), encoding="utf-8")
    return SUGGESTIONS_FILE


def load_suggestions() -> list[MealSuggestion]:
    """Carga las sugerencias desde data/suggestions.json."""
    path = ensure_suggestions_file()
    raw = json.loads(path.read_text(encoding="utf-8"))
    return [MealSuggestion.from_dict(item) for item in raw.get("suggestions", [])]


def save_suggestions(suggestions: list[MealSuggestion]) -> None:
    """Guarda las sugerencias en data/suggestions.json."""
    path = ensure_suggestions_file()
    payload = {"suggestions": [s.to_dict() for s in suggestions]}
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")


def save_suggestion_image(source_file_path: str) -> str:
    """Copia la imagen seleccionada a data/images/suggestions/ y devuelve la ruta guardada."""
    ensure_suggestions_file()
    src = Path(source_file_path)
    if not src.is_file():
        return ""
    ext = src.suffix.lower() if src.suffix.lower() in {".png", ".jpg", ".jpeg"} else ".png"
    dest_name = f"sug_{uuid.uuid4().hex[:10]}{ext}"
    dest = SUGGESTIONS_IMAGES_DIR / dest_name
    shutil.copy2(src, dest)
    return str(dest)


def delete_image_if_exists(image_path: str) -> None:
    """Elimina el archivo de imagen del disco si existe y pertenece a la carpeta de sugerencias."""
    if not image_path:
        return
    target = Path(image_path)
    try:
        resolved_target = target.resolve()
        resolved_dir = SUGGESTIONS_IMAGES_DIR.resolve()
        if resolved_target.is_file() and resolved_dir in resolved_target.parents:
            resolved_target.unlink()
    except OSError:
        pass


def submit_meal_suggestion(
    title: str,
    ingredients: list[str],
    steps_raw: str,
    image_path: str,
    suggested_by: str,
) -> tuple[bool, str]:
    """Valida y guarda una comida sugerida en data/suggestions.json."""
    clean_title = title.strip()
    normalized_ings = [normalize_ingredient(i) for i in ingredients if normalize_ingredient(i)]
    normalized_ings = list(dict.fromkeys(normalized_ings))
    steps = [line.strip() for line in steps_raw.splitlines() if line.strip()]

    if not clean_title or not normalized_ings or not steps:
        if image_path:
            delete_image_if_exists(image_path)
        return False, t.MSG_EMPTY_FIELDS

    suggestions = load_suggestions()
    new_sug = MealSuggestion(
        suggestion_id=f"sug-{uuid.uuid4().hex[:8]}",
        title=clean_title,
        ingredients=normalized_ings,
        steps=steps,
        image_path=image_path,
        suggested_by=suggested_by,
        status="pending",
    )
    suggestions.append(new_sug)
    save_suggestions(suggestions)
    return True, t.MSG_SUGGESTION_SAVED


def get_pending_suggestions() -> list[MealSuggestion]:
    """Devuelve las sugerencias pendientes de revisión para el administrador."""
    return [s for s in load_suggestions() if s.status == "pending"]


def approve_suggestion(suggestion_id: str) -> tuple[bool, str]:
    """Aprueba una sugerencia y la incorpora a data/recipes.json para '¿Qué puedo cocinar?'."""
    suggestions = load_suggestions()
    target = next((s for s in suggestions if s.suggestion_id == suggestion_id), None)
    if not target:
        return False, t.MSG_INVALID_CREDENTIALS

    target.status = "approved"
    save_suggestions(suggestions)

    recipes = load_recipes()
    new_recipe = Recipe(
        recipe_id=f"rec-{uuid.uuid4().hex[:8]}",
        title=target.title,
        ingredients=list(target.ingredients),
        steps=list(target.steps),
        image_path=target.image_path,
    )
    recipes.append(new_recipe)
    save_recipes(recipes)
    return True, t.MSG_APPROVED


def reject_suggestion(suggestion_id: str) -> tuple[bool, str]:
    """Deniega una sugerencia y borra su foto desde los archivos del programa."""
    suggestions = load_suggestions()
    target = next((s for s in suggestions if s.suggestion_id == suggestion_id), None)
    if not target:
        return False, t.MSG_INVALID_CREDENTIALS

    delete_image_if_exists(target.image_path)
    target.image_path = ""
    target.status = "rejected"
    save_suggestions(suggestions)
    return True, t.MSG_REJECTED