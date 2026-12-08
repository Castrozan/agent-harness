from index_freshness import MARKDOWN_SUFFIX


def collection_configuration(collection):
    return {
        "path": collection["path"],
        "pattern": f"**/*{MARKDOWN_SUFFIX}",
        "ignore": collection["ignoredRelativePaths"],
    }


def index_configuration(settings):
    return {
        "models": {"embed": settings["embeddingModel"]},
        "collections": {
            name: collection_configuration(collection)
            for name, collection in settings["collections"].items()
        },
    }
