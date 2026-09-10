"""
Purpose: gibs.tile_layers() returns well-formed WMTS URL templates with the
         {z}/{y}/{x} placeholders Leaflet needs and a NASA attribution.
Inputs:  none.
Outputs: pytest assertions.
"""
from app.providers import gibs


def test_tile_layers_shape():
    layers = gibs.tile_layers()
    ids = {layer["id"] for layer in layers}
    assert {"NDVI", "TRUE_COLOR"} <= ids
    for layer in layers:
        assert "{z}" in layer["url_template"]
        assert "{x}" in layer["url_template"]
        assert "{y}" in layer["url_template"]
        assert "NASA" in layer["attribution"]
        assert layer["nombre"]
        assert layer["tipo"] in {"visual", "indice"}
