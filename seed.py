"""Popula o Supabase com dados de desenvolvimento.

Execute a partir da raiz do projeto:

    python seed.py

O script pode ser executado mais de uma vez. Ele recria apenas os veiculos da
empresa vinculada ao usuario de seed e nao altera as demais empresas.
"""

import math
import os
import sys
from datetime import datetime, timedelta, timezone
from typing import Any

import bcrypt
from dotenv import load_dotenv


SEED_EMAIL = "admin@seed.local"
SEED_PASSWORD = "Admin@123"
SEED_COMPANY = {
    "nome": "Estacionamento Seed",
    "preco_moto": 8.0,
    "preco_carro": 12.0,
    "preco_caminhao": 20.0,
    "quantidade_vagas": 20,
}


def _get_supabase_client() -> Any:
    load_dotenv()

    missing = [
        variable
        for variable in ("SUPABASE_URL", "SUPABASE_KEY")
        if not os.getenv(variable)
    ]
    if missing:
        variables = ", ".join(missing)
        raise RuntimeError(f"Variaveis de ambiente ausentes: {variables}.")

    from app.database.supabase_client import supabase

    return supabase


def _password_hash(password: str) -> str:
    return bcrypt.hashpw(
        password.encode("utf-8"),
        bcrypt.gensalt(),
    ).decode("utf-8")


def _find_seed_user(client: Any) -> dict[str, Any] | None:
    response = (
        client.table("usuarios")
        .select("id, email, empresa_id")
        .eq("email", SEED_EMAIL)
        .execute()
    )
    return response.data[0] if response.data else None


def _create_or_update_tenant(client: Any) -> tuple[int, bool]:
    user = _find_seed_user(client)
    password_hash = _password_hash(SEED_PASSWORD)

    if user:
        company_id = user["empresa_id"]
        company_response = (
            client.table("empresas")
            .update(SEED_COMPANY)
            .eq("id", company_id)
            .execute()
        )
        if not company_response.data:
            raise RuntimeError("A empresa vinculada ao usuario de seed nao existe.")

        (
            client.table("usuarios")
            .update({"senha": password_hash})
            .eq("id", user["id"])
            .execute()
        )
        return company_id, False

    company_response = client.table("empresas").insert(SEED_COMPANY).execute()
    company = company_response.data[0]

    try:
        (
            client.table("usuarios")
            .insert(
                {
                    "email": SEED_EMAIL,
                    "senha": password_hash,
                    "empresa_id": company["id"],
                }
            )
            .execute()
        )
    except Exception:
        client.table("empresas").delete().eq("id", company["id"]).execute()
        raise

    return company["id"], True


def _parked_vehicles(company_id: int, now: datetime) -> list[dict[str, Any]]:
    return [
        {
            "empresa_id": company_id,
            "placa": "SED1A01",
            "tipo": "moto",
            "cor": "Preta",
            "marca": "Honda",
            "modelo": "CG 160",
            "observacoes": "Capacete guardado na recepcao",
            "hora_entrada": (now - timedelta(minutes=35)).isoformat(),
            "status": "estacionado",
        },
        {
            "empresa_id": company_id,
            "placa": "SED2B02",
            "tipo": "carro",
            "cor": "Prata",
            "marca": "Toyota",
            "modelo": "Corolla",
            "observacoes": None,
            "hora_entrada": (now - timedelta(hours=2, minutes=15)).isoformat(),
            "status": "estacionado",
        },
        {
            "empresa_id": company_id,
            "placa": "SED3C03",
            "tipo": "caminhao",
            "cor": "Branca",
            "marca": "Volvo",
            "modelo": "VM 270",
            "observacoes": "Veiculo de carga",
            "hora_entrada": (now - timedelta(hours=4, minutes=20)).isoformat(),
            "status": "estacionado",
        },
    ]


def _finished_vehicle(
    company_id: int,
    *,
    plate: str,
    vehicle_type: str,
    color: str,
    brand: str,
    model: str,
    hourly_price: float,
    parked_for: timedelta,
    exited_ago: timedelta,
    discount: float,
    now: datetime,
) -> dict[str, Any]:
    exit_time = now - exited_ago
    entry_time = exit_time - parked_for
    billed_hours = max(math.ceil(parked_for.total_seconds() / 3600), 1)
    total = round(billed_hours * hourly_price, 2)
    paid = round(total * (1 - discount / 100), 2)

    return {
        "empresa_id": company_id,
        "placa": plate,
        "tipo": vehicle_type,
        "cor": color,
        "marca": brand,
        "modelo": model,
        "observacoes": None,
        "hora_entrada": entry_time.isoformat(),
        "hora_saida": exit_time.isoformat(),
        "valor_total": total,
        "desconto": discount,
        "valor_pago": paid,
        "status": "finalizado",
    }


def _finished_vehicles(company_id: int, now: datetime) -> list[dict[str, Any]]:
    return [
        _finished_vehicle(
            company_id,
            plate="HIS1A01",
            vehicle_type="moto",
            color="Vermelha",
            brand="Yamaha",
            model="Fazer 250",
            hourly_price=SEED_COMPANY["preco_moto"],
            parked_for=timedelta(hours=1, minutes=20),
            exited_ago=timedelta(minutes=15),
            discount=0,
            now=now,
        ),
        _finished_vehicle(
            company_id,
            plate="HIS2B02",
            vehicle_type="carro",
            color="Azul",
            brand="Hyundai",
            model="HB20",
            hourly_price=SEED_COMPANY["preco_carro"],
            parked_for=timedelta(hours=2, minutes=40),
            exited_ago=timedelta(hours=1),
            discount=10,
            now=now,
        ),
        _finished_vehicle(
            company_id,
            plate="HIS3C03",
            vehicle_type="caminhao",
            color="Cinza",
            brand="Mercedes-Benz",
            model="Atego 1719",
            hourly_price=SEED_COMPANY["preco_caminhao"],
            parked_for=timedelta(hours=3, minutes=10),
            exited_ago=timedelta(hours=2),
            discount=5,
            now=now,
        ),
    ]


def seed() -> None:
    client = _get_supabase_client()
    company_id, created = _create_or_update_tenant(client)

    client.table("veiculos").delete().eq("empresa_id", company_id).execute()

    now = datetime.now(timezone.utc)
    vehicles = [
        *_parked_vehicles(company_id, now),
        *_finished_vehicles(company_id, now),
    ]
    client.table("veiculos").insert(vehicles).execute()

    action = "criada" if created else "atualizada"
    print(f"Empresa de seed {action} com sucesso (id={company_id}).")
    print(f"Veiculos inseridos: {len(vehicles)} (3 estacionados, 3 finalizados).")
    print(f"Login: {SEED_EMAIL}")
    print(f"Senha: {SEED_PASSWORD}")


if __name__ == "__main__":
    try:
        seed()
    except Exception as error:
        print(f"Erro ao executar o seed: {error}", file=sys.stderr)
        raise SystemExit(1) from error
