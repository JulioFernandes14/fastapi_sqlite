import math

from datetime import datetime, timezone, timedelta
from fastapi import HTTPException

from app.database.supabase_client import supabase
from app.models import empresa_model

TZ_LOCAL = timezone(timedelta(hours=-3))


# ------------------------------------------------------------
# Helpers de cálculo
# ------------------------------------------------------------
def _agora():
    return datetime.now(timezone.utc)


def _parse_dt(valor):
    """Converte o timestamp ISO do Supabase em datetime tz-aware."""
    if isinstance(valor, datetime):
        dt = valor
    else:
        dt = datetime.fromisoformat(valor)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def _preco_do_tipo(empresa, tipo):
    return float({
        "moto": empresa["preco_moto"],
        "carro": empresa["preco_carro"],
        "caminhao": empresa["preco_caminhao"],
    }[tipo])


def _horas_cobradas(entrada, ate):
    """
    Horas cobradas: fração de hora conta como hora cheia (sem desconto).
    Ex.: 1h30 -> 2 horas. Mínimo de 1 hora.
    """
    segundos = (ate - entrada).total_seconds()
    horas = math.ceil(segundos / 3600)
    return max(horas, 1)


def _tempo_estacionado_str(entrada, ate):
    total_min = int((ate - entrada).total_seconds() // 60)
    horas, minutos = divmod(total_min, 60)
    return f"{horas}h{minutos:02d}m"


def _resumo(veiculo, empresa, ate=None):
    """
    Monta o resumo de um veículo. Se estiver 'estacionado', calcula o
    valor PARCIAL (quanto pagaria se saísse agora). Se 'finalizado',
    devolve os valores já registrados na saída.
    """
    entrada = _parse_dt(veiculo["hora_entrada"])
    preco_hora = _preco_do_tipo(empresa, veiculo["tipo"])

    base = {
        "id": veiculo["id"],
        "placa": veiculo["placa"],
        "tipo": veiculo["tipo"],
        "cor": veiculo["cor"],
        "marca": veiculo["marca"],
        "modelo": veiculo["modelo"],
        "observacoes": veiculo.get("observacoes"),
        "hora_entrada": veiculo["hora_entrada"],
        "status": veiculo["status"],
        "preco_hora": preco_hora,
    }

    if veiculo["status"] == "estacionado":
        agora = ate or _agora()
        horas = _horas_cobradas(entrada, agora)
        base["tempo_estacionado"] = _tempo_estacionado_str(entrada, agora)
        base["horas_cobradas"] = horas
        base["valor_parcial"] = round(horas * preco_hora, 2)
    else:
        saida = _parse_dt(veiculo["hora_saida"])
        base["hora_saida"] = veiculo["hora_saida"]
        base["tempo_estacionado"] = _tempo_estacionado_str(entrada, saida)
        base["valor_total"] = float(veiculo["valor_total"]) if veiculo.get("valor_total") is not None else None
        base["desconto"] = float(veiculo["desconto"])
        base["valor_pago"] = float(veiculo["valor_pago"]) if veiculo.get("valor_pago") is not None else None

    return base


# ------------------------------------------------------------
# Operações
# ------------------------------------------------------------
def contar_estacionados(empresa_id):
    response = (
        supabase
        .table("veiculos")
        .select("id", count="exact")
        .eq("empresa_id", empresa_id)
        .eq("status", "estacionado")
        .execute()
    )
    return response.count or 0


def registrar_entrada(empresa_id, dados):
    empresa = empresa_model.buscar_empresa(empresa_id)

    # tem vaga disponível?
    ocupadas = contar_estacionados(empresa_id)
    if ocupadas >= empresa["quantidade_vagas"]:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Estacionamento lotado: {ocupadas} de "
                f"{empresa['quantidade_vagas']} vagas ocupadas."
            ),
        )

    # já existe esse veículo estacionado?
    ativo = (
        supabase
        .table("veiculos")
        .select("id")
        .eq("empresa_id", empresa_id)
        .eq("placa", dados["placa"])
        .eq("status", "estacionado")
        .execute()
    )
    if ativo.data:
        raise HTTPException(
            status_code=400,
            detail="Já existe um veículo com essa placa estacionado."
        )

    registro = {
        "empresa_id": empresa_id,
        "placa": dados["placa"],
        "tipo": dados["tipo"],
        "cor": dados["cor"],
        "marca": dados["marca"],
        "modelo": dados["modelo"],
        "observacoes": dados.get("observacoes"),
        # hora_entrada é definida pela API (não confia no cliente)
        "hora_entrada": _agora().isoformat(),
        "status": "estacionado",
    }

    response = supabase.table("veiculos").insert(registro).execute()
    return response.data[0]


def _buscar_registro(empresa_id, veiculo_id):
    response = (
        supabase
        .table("veiculos")
        .select("*")
        .eq("id", veiculo_id)
        .eq("empresa_id", empresa_id)
        .execute()
    )
    if not response.data:
        raise HTTPException(status_code=404, detail="Veículo não encontrado.")
    return response.data[0]


def listar_estacionados(empresa_id):
    empresa = empresa_model.buscar_empresa(empresa_id)

    response = (
        supabase
        .table("veiculos")
        .select("*")
        .eq("empresa_id", empresa_id)
        .eq("status", "estacionado")
        .order("hora_entrada", desc=False)
        .execute()
    )

    return [_resumo(v, empresa) for v in response.data]


def buscar_veiculo(empresa_id, veiculo_id):
    empresa = empresa_model.buscar_empresa(empresa_id)
    veiculo = _buscar_registro(empresa_id, veiculo_id)
    return _resumo(veiculo, empresa)


def registrar_saida(empresa_id, veiculo_id, desconto, valor_pago):
    empresa = empresa_model.buscar_empresa(empresa_id)
    veiculo = _buscar_registro(empresa_id, veiculo_id)

    if veiculo["status"] == "finalizado":
        raise HTTPException(
            status_code=400,
            detail="Este veículo já teve a saída registrada."
        )

    entrada = _parse_dt(veiculo["hora_entrada"])
    saida = _agora()
    preco_hora = _preco_do_tipo(empresa, veiculo["tipo"])
    horas = _horas_cobradas(entrada, saida)

    valor_total = round(horas * preco_hora, 2)
    valor_esperado = round(valor_total * (1 - desconto / 100), 2)

    # o valor pago tem que bater com o valor cheio ou com o valor já com desconto
    if round(valor_pago, 2) != valor_esperado:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Valor pago (R$ {valor_pago:.2f}) não confere. "
                f"Com {desconto:.0f}% de desconto o valor deveria ser "
                f"R$ {valor_esperado:.2f} (valor cheio: R$ {valor_total:.2f})."
            ),
        )

    response = (
        supabase
        .table("veiculos")
        .update({
            "hora_saida": saida.isoformat(),
            "valor_total": valor_total,
            "desconto": desconto,
            "valor_pago": round(valor_pago, 2),
            "status": "finalizado",
        })
        .eq("id", veiculo_id)
        .eq("empresa_id", empresa_id)
        .execute()
    )

    return _resumo(response.data[0], empresa)


def historico(empresa_id):
    empresa = empresa_model.buscar_empresa(empresa_id)

    response = (
        supabase
        .table("veiculos")
        .select("*")
        .eq("empresa_id", empresa_id)
        .eq("status", "finalizado")
        .order("hora_saida", desc=True)
        .execute()
    )

    return [_resumo(v, empresa) for v in response.data]


def _janela_dia_corrente():
    """Retorna (inicio, fim) do dia de hoje em UTC, com base no fuso local."""
    agora_local = _agora().astimezone(TZ_LOCAL)
    inicio_local = agora_local.replace(hour=0, minute=0, second=0, microsecond=0)
    fim_local = inicio_local + timedelta(days=1)
    return inicio_local.astimezone(timezone.utc), fim_local.astimezone(timezone.utc)


def dashboard(empresa_id):
    empresa = empresa_model.buscar_empresa(empresa_id)
    vagas = empresa["quantidade_vagas"]

    ocupadas = contar_estacionados(empresa_id)
    livres = max(vagas - ocupadas, 0)
    ocupacao_pct = round(ocupadas / vagas * 100, 1) if vagas else 0.0

    inicio_utc, fim_utc = _janela_dia_corrente()

    # --- finalizados hoje (por hora_saida): receita ---
    saidas = (
        supabase
        .table("veiculos")
        .select("*")
        .eq("empresa_id", empresa_id)
        .eq("status", "finalizado")
        .gte("hora_saida", inicio_utc.isoformat())
        .lt("hora_saida", fim_utc.isoformat())
        .execute()
    ).data

    receita_dia = round(sum(float(v.get("valor_pago") or 0) for v in saidas), 2)

    receita_por_hora_map = {h: 0.0 for h in range(24)}
    for v in saidas:
        h = _parse_dt(v["hora_saida"]).astimezone(TZ_LOCAL).hour
        receita_por_hora_map[h] += float(v.get("valor_pago") or 0)
    receita_por_hora = [
        {"hora": h, "receita": round(receita_por_hora_map[h], 2)} for h in range(24)
    ]

    # --- entradas hoje (por hora_entrada): tráfego ---
    entradas = (
        supabase
        .table("veiculos")
        .select("hora_entrada")
        .eq("empresa_id", empresa_id)
        .gte("hora_entrada", inicio_utc.isoformat())
        .lt("hora_entrada", fim_utc.isoformat())
        .execute()
    ).data

    trafego_por_hora_map = {h: 0 for h in range(24)}
    for v in entradas:
        h = _parse_dt(v["hora_entrada"]).astimezone(TZ_LOCAL).hour
        trafego_por_hora_map[h] += 1
    trafego_por_hora = [
        {"hora": h, "entradas": trafego_por_hora_map[h]} for h in range(24)
    ]

    # --- últimas 5 entradas (com seus dados) ---
    ultimas = (
        supabase
        .table("veiculos")
        .select("*")
        .eq("empresa_id", empresa_id)
        .order("hora_entrada", desc=True)
        .limit(5)
        .execute()
    ).data
    ultimas_entradas = [_resumo(v, empresa) for v in ultimas]

    return {
        "vagas_ocupadas": ocupadas,
        "vagas_livres": livres,
        "quantidade_vagas": vagas,
        "ocupacao_percentual": ocupacao_pct,
        "receita_dia": receita_dia,
        "receita_por_hora": receita_por_hora,
        "trafego_por_hora": trafego_por_hora,
        "ultimas_entradas": ultimas_entradas,
    }
