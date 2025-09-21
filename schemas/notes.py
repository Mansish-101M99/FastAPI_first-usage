
def Note_log_info(item) -> dict:
    if not item:
        return None
    return {
        "id": str(item["_id"]) if "_id" in item else None,
        "title": item.get("title", ""),
        "desc": item.get("desc", ""),
        "important": item.get("important", False),
        "created_at": item.get("created_at"),
        "updated_at": item.get("updated_at")
    }

def note_entity(items) -> list:
    if not items:
        return []
    # Handle both single document and list of documents
    if isinstance(items, dict):
        return [Note_log_info(items)]
    return [Note_log_info(item) for item in items if item]
