from flask import Flask, jsonify, request
from flask_cors import CORS

app = Flask(__name__)
CORS(app)  # This will enable CORS for all routes

POSTS = [
    {"id": 1, "title": "First post", "content": "This is the first post."},
    {"id": 2, "title": "Second post", "content": "This is the second post."},
]


def find_post_by_id(post_id: int) -> dict | None:
    """Return the post matching post_id, or None if not found."""
    return next((post for post in POSTS if post["id"] == post_id), None)


@app.route('/api/posts', methods=['GET'])
def get_posts():
    sort_field = request.args.get("sort")
    direction = request.args.get("reverse")

    valid_sort_fields = {"title", "content"}
    valid_directions = {"FALSE", "TRUE"}

    if sort_field is not None and sort_field not in valid_sort_fields:
        return jsonify({
            "error": f"Invalid sort field '{sort_field}'. Allowed values: title, content."
        }), 400

    if direction is not None and direction not in valid_directions:
        return jsonify({
            "error": f"Invalid reverse argument '{direction}'. Allowed values: TRUE, FALSE."
        }), 400

    if sort_field is None:
        return jsonify(POSTS), 200

    reverse = direction == "TRUE"
    sorted_posts = sorted(
        POSTS,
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

    new_id = max((post["id"] for post in POSTS), default=0) + 1
    new_post = {
        "id": new_id,
        "title": str(data["title"]).strip(),
        "content": str(data["content"]).strip(),
    }
    POSTS.append(new_post)
    return jsonify(new_post), 201


@app.route('/api/posts/search', methods=['GET'])
def search_posts():
    title_query = request.args.get("title", "").strip().lower()
    content_query = request.args.get("content", "").strip().lower()

    if not title_query and not content_query:
        return jsonify([]), 200

    matching_posts = [
        post for post in POSTS
        if (title_query and title_query in post["title"].lower())
        or (content_query and content_query in post["content"].lower())
    ]
    return jsonify(matching_posts), 200


@app.route('/api/posts/<int:post_id>', methods=['DELETE'])
def delete_post(post_id: int):
    post = find_post_by_id(post_id)
    if post is None:
        return jsonify({"error": f"Post with id {post_id} not found."}), 404

    POSTS.remove(post)
    return jsonify({
        "message": f"Post with id {post_id} has been deleted successfully."
    }), 200


@app.route('/api/posts/<int:post_id>', methods=['PUT'])
def update_post(post_id: int):
    post = find_post_by_id(post_id)
    if post is None:
        return jsonify({"error": f"Post with id {post_id} not found."}), 404

    data = request.get_json(silent=True)
    if data is None:
        return jsonify({"error": "Request body must be valid JSON."}), 400

    if "title" in data and str(data["title"]).strip():
        post["title"] = str(data["title"]).strip()
    if "content" in data and str(data["content"]).strip():
        post["content"] = str(data["content"]).strip()

    return jsonify(post), 200


if __name__ == '__main__':
    app.run(host="0.0.0.0", port=5002, debug=True)
