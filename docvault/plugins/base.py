from abc import ABC, abstractmethod


class Plugin(ABC):
    name = "base"
    version = "0.1.0"
    description = ""

    @abstractmethod
    def on_doc_create(self, doc):
        pass

    @abstractmethod
    def on_doc_update(self, doc):
        pass

    @abstractmethod
    def on_doc_delete(self, doc_id):
        pass

    def on_search(self, query, results):
        return results

    def on_export(self, docs, format_name):
        return docs


class PluginManager:
    def __init__(self):
        self._plugins: list[Plugin] = []

    def register(self, plugin: Plugin):
        self._plugins.append(plugin)

    def unregister(self, name: str):
        self._plugins = [p for p in self._plugins if p.name != name]

    def get_plugins(self) -> list[dict]:
        return [
            {"name": p.name, "version": p.version, "description": p.description}
            for p in self._plugins
        ]

    def notify_create(self, doc):
        for plugin in self._plugins:
            try:
                plugin.on_doc_create(doc)
            except Exception:
                pass

    def notify_update(self, doc):
        for plugin in self._plugins:
            try:
                plugin.on_doc_update(doc)
            except Exception:
                pass

    def notify_delete(self, doc_id):
        for plugin in self._plugins:
            try:
                plugin.on_doc_delete(doc_id)
            except Exception:
                pass

    def filter_search(self, query, results):
        for plugin in self._plugins:
            try:
                results = plugin.on_search(query, results)
            except Exception:
                pass
        return results
