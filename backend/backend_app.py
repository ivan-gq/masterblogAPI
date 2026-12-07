import json
from pathlib import Path
from flask import Flask, jsonify, request
from flask_cors import CORS
from flask_swagger_ui import get_swaggerui_blueprint

app = Flask(__name__)
CORS(app)  # This will enable CORS for all routes

SWAGGER_URL = "/api/docs"
API_URL = "/static/masterblog.json"

swagger_ui_blueprint = get_swaggerui_blueprint(
    SWAGGER_URL,
    API_URL,
    config={
        "app_name": "Masterblog API"
    }
)
app.register_blueprint(swagger_ui_blueprint, url_prefix=SWAGGER_URL)

POSTS_FILE = Path(__file__).resolve().parent / "posts.json"

DEFAULT_POSTS = [
    {"id": 1, "title": "First post", "content": "This is the first post."},
    {"id": 2, "title": "Second post", "content": "This is the second post."},
]


class StorageError(Exception):
    """Raised when reading from or writing to posts.json fails."""


@app.errorhandler(StorageError)
def handle_storage_error(error: StorageError):
    return jsonify({"error": str(error)}), 500


def load_posts() -> list[dict]:
    """Load blog posts from posts.json, seeding defaults if the file does not exist."""
    if not POSTS_FILE.exists():
        save_posts(DEFAULT_POSTS)
        return [post.copy() for post in DEFAULT_POSTS]

    try:
        with POSTS_FILE.open("r", encoding="utf-8") as file:
            data = json.load(file)
    except json.JSONDecodeError as exc:
        raise StorageError(f"Storage file contains invalid JSON: {exc.msg}") from exc
    except OSError as exc:
        raise StorageError(f"Unable to read storage file: {exc.strerror}") from exc

    if not isinstance(data, list):
        raise StorageError("Storage file format error: expected a JSON list of posts.")

    return data


def save_posts(posts: list[dict]) -> None:
    """Persist the full list of blog posts to posts.json."""
    try:
        with POSTS_FILE.open("w", encoding="utf-8") as file:
            json.dump(posts, file, indent=2, ensure_ascii=False)
    except OSError as exc:
        raise StorageError(f"Unable to write to storage file: {exc.strerror}") from exc


def find_post_by_id(posts: list[dict], post_id: int) -> dict | None:
    """Return the post matching post_id, or None if not found."""
    return next((post for post in posts if post["id"] == post_id), None)


@app.route('/api/posts', methods=['GET'])
def get_posts():
    sort_field = request.args.get("sort")
    direction = request.args.get("direction")

    valid_sort_fields = {"title", "content"}
    valid_directions = {"asc", "desc"}

    if sort_field is not None and sort_field not in valid_sort_fields:
        return jsonify({
            "error": f"Invalid sort field '{sort_field}'. Allowed values: title, content."
        }), 400

    if direction is not None and direction not in valid_directions:
        return jsonify({
            "error": f"Invalid direction '{direction}'. Allowed values: asc, desc."
        }), 400

    posts = load_posts()

    if sort_field is None:
        return jsonify(posts), 200

    reverse = direction == "desc"
    sorted_posts = sorted(
        posts,
        key=lambda post: post[sort_field].lower(),
        reverse=reverse,
    )
    return jsonify(sorted_posts), 200


@app.route('/api/posts', methods=['POST'])
def add_post():
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "Request body must be valid JSON."}), 400

    missing_fields = [
        field for field in ("title", "content")
        if field not in data or not str(data[field]).strip()
    ]
    if missing_fields:
        return jsonify({
            "error": f"Missing required field(s): {', '.join(missing_fields)}"
        }), 400

    posts = load_posts()
    new_id = max((post["id"] for post in posts), default=0) + 1
    new_post = {
        "id": new_id,
        "title": str(data["title"]).strip(),
        "content": str(data["content"]).strip(),
    }
    posts.append(new_post)
    save_posts(posts)
    return jsonify(new_post), 201


@app.route('/api/posts/search', methods=['GET'])
def search_posts():
    title_query = request.args.get("title", "").strip().lower()
    content_query = request.args.get("content", "").strip().lower()

    if not title_query and not content_query:
        return jsonify([]), 200

    posts = load_posts()
    matching_posts = [
        post for post in posts
        if (title_query and title_query in post["title"].lower())
        or (content_query and content_query in post["content"].lower())
    ]
    return jsonify(matching_posts), 200


@app.route('/api/posts/<int:post_id>', methods=['DELETE'])
def delete_post(post_id: int):
    posts = load_posts()
    post = find_post_by_id(posts, post_id)
    if post is None:
        return jsonify({"error": f"Post with id {post_id} not found."}), 404

    posts.remove(post)
    save_posts(posts)
    return jsonify({
        "message": f"Post with id {post_id} has been deleted successfully."
    }), 200


@app.route('/api/posts/<int:post_id>', methods=['PUT'])
def update_post(post_id: int):
    posts = load_posts()
    post = find_post_by_id(posts, post_id)
    if post is None:
        return jsonify({"error": f"Post with id {post_id} not found."}), 404

    data = request.get_json(silent=True)
    if data is None:
        return jsonify({"error": "Request body must be valid JSON."}), 400

    if "title" in data and str(data["title"]).strip():
        post["title"] = str(data["title"]).strip()
    if "content" in data and str(data["content"]).strip():
        post["content"] = str(data["content"]).strip()

    save_posts(posts)
    return jsonify(post), 200


if __name__ == '__main__':
    app.run(host="0.0.0.0", port=5002, debug=True)