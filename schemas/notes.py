
def Note_log_info(item) -> dict:
    return {
        "id": str(item["_id"]),
        "title": item["title"],
        "desc": item["desc"],
        "important": item["important"],
        "created_at": item.get("created_at"),
        "updated_at": item.get("updated_at")
    }

def note_entity(items) -> list:
    return [Note_log_info(item) for item in items] 
