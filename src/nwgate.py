"""Removed former fake north-west gate.

User ruling and 720yun/Esri audit confirm there is no north-west guardhouse or
barrier across Minda Road at (-72, 145.5), and (-182.5, 122) is a public road
junction rather than a campus gate. The real south-west gate coordinate is not
yet pinned down, so this module intentionally emits no geometry. plan.py no
longer places or reserves a gate component for it.
"""


def build(g):
    """No-op kept only so legacy callers never recreate the fake gate."""
    return None
