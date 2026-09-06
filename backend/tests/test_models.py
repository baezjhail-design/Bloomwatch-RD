"""
Purpose: Validate the domain models: every model serializes and deserializes
         losslessly, and Recomendacion cannot be built without human confirmation.
Inputs:  In-process construction of model instances.
Outputs: Pass/fail assertions.
"""
from datetime import date, datetime, timezone

import pytest
from pydantic import BaseModel, ValidationError

from app.models import (
    Alerta,
    Coordenada,
    EstadoZona,
    EventoOperativo,
    LecturaRemota,
    Predio,
    Recomendacion,
    Zona,
)

NOW = datetime(2026, 9, 1, 12, 0, tzinfo=timezone.utc)


def _zona(codigo: str = "B2") -> Zona:
    return Zona(
        id=f"z-{codigo}",
        predio_id="p-1",
        codigo=codigo,
        fila=1,
        columna=1,
        poligono=[
            Coordenada(lat=19.0, lon=-70.5),
            Coordenada(lat=19.0, lon=-70.49),
            Coordenada(lat=18.99, lon=-70.49),
            Coordenada(lat=18.99, lon=-70.5),
        ],
        superficie_ha=2.0,
    )


def _one_of_each() -> list[BaseModel]:
    zona = _zona()
    return [
        Coordenada(lat=19.0, lon=-70.5),
        zona,
        Predio(
            id="p-1",
            nombre="Finca Demo",
            ubicacion=Coordenada(lat=19.0, lon=-70.5),
            superficie_ha=48.0,
            cultivo="banano",
            fecha_siembra=date(2025, 11, 15),
            zonas=[zona],
        ),
        LecturaRemota(
            id="lr-1",
            zona_id=zona.id,
            timestamp=NOW,
            ndvi=0.63,
            humedad_suelo_pct=41.5,
            temperatura_c=27.4,
            fuente="satelital",
        ),
        EventoOperativo(
            id="ev-1",
            zona_id=zona.id,
            timestamp=NOW,
            tipo="fertilizacion",
            dosis_l_m2=1.2,
            nutrientes={"N": 20, "P": 5, "K": 10},
            origen="sistema_externo",
        ),
        EstadoZona(
            zona_id=zona.id,
            timestamp=NOW,
            estado="atencion",
            score_salud=72.0,
            factores_riesgo=["humedad baja", "ndvi descendente"],
        ),
        Alerta(
            id="al-1",
            zona_id=zona.id,
            timestamp=NOW,
            severidad="critico",
            mensaje="NDVI cayo por debajo del umbral",
        ),
        Recomendacion(
            id="re-1",
            zona_id=zona.id,
            timestamp=NOW,
            accion="Programar riego suplementario",
            justificacion="Humedad de suelo 12 pts bajo el objetivo por 3 dias",
            parametros={"dosis_l_m2": 3.0, "ventana_h": 6},
            confianza=0.78,
        ),
    ]


@pytest.mark.parametrize("instance", _one_of_each(), ids=lambda m: type(m).__name__)
def test_model_roundtrips_through_dict_and_json(instance: BaseModel):
    model_cls = type(instance)
    assert model_cls.model_validate(instance.model_dump(mode="json")) == instance
    assert model_cls.model_validate_json(instance.model_dump_json()) == instance


def test_recomendacion_requires_human_confirmation_by_default():
    rec = Recomendacion(
        id="re-1",
        zona_id="z-1",
        timestamp=NOW,
        accion="x",
        justificacion="y",
        confianza=0.5,
    )
    assert rec.requiere_confirmacion_humana is True


def test_recomendacion_rejects_disabling_human_confirmation():
    with pytest.raises(ValidationError):
        Recomendacion(
            id="re-1",
            zona_id="z-1",
            timestamp=NOW,
            accion="x",
            justificacion="y",
            confianza=0.5,
            requiere_confirmacion_humana=False,
        )


def test_lectura_remota_rejects_ndvi_outside_range():
    with pytest.raises(ValidationError):
        LecturaRemota(
            id="lr-2",
            zona_id="z-1",
            timestamp=NOW,
            ndvi=1.4,
            humedad_suelo_pct=40.0,
            temperatura_c=27.0,
            fuente="sensor",
        )


def test_recomendacion_rejects_confianza_outside_unit_interval():
    with pytest.raises(ValidationError):
        Recomendacion(
            id="re-2",
            zona_id="z-1",
            timestamp=NOW,
            accion="x",
            justificacion="y",
            confianza=1.5,
        )


def test_zona_requires_polygon_with_at_least_three_points():
    with pytest.raises(ValidationError):
        Zona(
            id="z-1",
            predio_id="p-1",
            codigo="A1",
            fila=0,
            columna=0,
            poligono=[Coordenada(lat=0.0, lon=0.0), Coordenada(lat=1.0, lon=1.0)],
            superficie_ha=2.0,
        )
