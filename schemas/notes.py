
def Note_log_info(item) -> dict:
    return {
        "id": str(item["_id"]),
        "title": item["title"],
        "desc": item["desc"],
        "important": item["important"]
    }

def note_entity(items) -> list:
    return [Note_log_info(item) for item in items] 
