from core.store import write_new


def request(plan, folder, revision):
    # Independent file per request, no background service or executable payload.
    p = folder / "Concept.jarvis.json"
    write_new(p, dict(schema=1, units="m", revision=revision, concept=True, **plan))
    return p
