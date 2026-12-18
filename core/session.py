from config import ROOT
from core.store import Store, write_new
from house_design.brief import validate, missing
from house_design.layout import options, compare
from ai_engine.router import route


class Session:
    def __init__(self, root=ROOT):
        self.store = Store(root)
        self.version, brief = self.store.latest()
        self.brief = validate(brief)
        self.plans = []
        self.folder = None

    def replace(self, data):
        updated = validate(data)
        self.version = self.store.save(updated)
        self.brief = updated
        self.plans = []
        self.folder = None
        return self.preview()

    def command(self, text, cloud=False):
        self.store.record("command", text=text, cloud=cloud)
        if text.strip().lower() in ("compare", "status", "preview"):
            return self.preview()
        return self.replace(route(text, self.brief, cloud))

    def preview(self):
        if missing(self.brief):
            return "Please supply " + ", ".join(missing(self.brief))
        self.plans = options(self.brief)
        return compare(self.plans)

    def output(self, index, confirm, pricing=None):
        if index not in (0, 1) or not self.plans:
            raise ValueError("Preview an option first")
        version = self.version
        plan = self.plans[index]
        if plan != options(self.brief)[index] or self.store.latest() != (version, self.brief):
            raise ValueError("Brief changed. Reload and review.")
        if confirm(plan) is not True:
            raise PermissionError("Export cancelled")
        if (
            version != self.version
            or plan != options(self.brief)[index]
            or self.store.latest() != (version, self.brief)
        ):
            raise ValueError("Stale approval")
        from autocad.drawing import draw
        from controllers.revit import request
        from office.workbook import workbook
        from office.reports import report, presentation

        folder = self.store.folder()
        self.store.record(
            "layout_approved_for_concept",
            revision=version,
            option=plan["option"],
            folder=folder.name,
        )
        try:
            write_new(folder / "brief.json", self.brief)
            if pricing:
                if set(pricing) - {"measurements", "rates"}:
                    raise ValueError("Invalid costing file")
                write_new(folder / "inputs.json", pricing)
            workbook(folder / "BOQ.xlsx", plan, **(pricing or {}))
            report(folder / "Review.docx", plan)
            presentation(folder / "Concept.pptx", plan)
            draw(plan, folder / "Concept.dxf")
            request(plan, folder, version)
            write_new(folder / "complete.json", {"revision": version, "option": plan["option"]})
        except Exception as e:
            self.store.record("incomplete", folder=folder.name, error=str(e))
            raise
        self.store.record("export", folder=folder.name)
        self.folder = folder
        return folder
