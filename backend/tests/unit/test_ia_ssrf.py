"""Guarda de SSRF do endereço do provedor genérico (D5), com resolvedor de DNS falso."""

import pytest

from app.ia.ssrf import EnderecoNaoPermitido, validar_endereco


def _resolvedor(*ips: str):
    async def resolver(host: str, porta: int) -> list[str]:
        return list(ips)

    return resolver


async def test_endereco_https_publico_e_aceito_e_devolve_o_ip_para_conectar() -> None:
    validado = await validar_endereco("https://api.exemplo.com/v1", _resolvedor("93.184.216.34"))

    assert validado.host == "api.exemplo.com"
    assert validado.porta == 443
    assert validado.ip == "93.184.216.34"


async def test_porta_informada_e_preservada() -> None:
    validado = await validar_endereco(
        "https://api.exemplo.com:8443/v1", _resolvedor("93.184.216.34")
    )

    assert validado.porta == 8443


async def test_endereco_publico_ipv6_e_aceito() -> None:
    validado = await validar_endereco(
        "https://api.exemplo.com", _resolvedor("2606:2800:220:1:248:1893:25c8:1946")
    )

    assert validado.ip == "2606:2800:220:1:248:1893:25c8:1946"


@pytest.mark.parametrize(
    "url", ["http://api.exemplo.com", "ftp://api.exemplo.com", "api.exemplo.com"]
)
async def test_endereco_sem_https_e_recusado(url: str) -> None:
    with pytest.raises(EnderecoNaoPermitido, match="HTTPS"):
        await validar_endereco(url, _resolvedor("93.184.216.34"))


async def test_endereco_sem_host_e_recusado() -> None:
    with pytest.raises(EnderecoNaoPermitido):
        await validar_endereco("https:///v1", _resolvedor("93.184.216.34"))


@pytest.mark.parametrize(
    "ip",
    [
        "127.0.0.1",  # loopback
        "127.1.2.3",  # loopback (toda a faixa 127/8)
        "::1",  # loopback IPv6
        "::ffff:127.0.0.1",  # IPv4 de loopback mapeado em IPv6
        "10.0.0.5",  # rede privada
        "172.16.0.1",  # rede privada
        "192.168.1.1",  # rede privada
        "169.254.169.254",  # link-local: metadados de nuvem
        "fe80::1",  # link-local IPv6
        "fc00::1",  # endereço local único IPv6
        "100.64.0.1",  # espaço compartilhado (CGNAT)
        "0.0.0.0",  # não especificado
        "224.0.0.1",  # multicast
        "240.0.0.1",  # reservado
    ],
)
async def test_nome_que_resolve_para_endereco_interno_e_recusado(ip: str) -> None:
    with pytest.raises(EnderecoNaoPermitido, match="rede interna"):
        await validar_endereco("https://api.exemplo.com", _resolvedor(ip))


async def test_nome_com_varios_ips_e_recusado_se_algum_for_interno() -> None:
    with pytest.raises(EnderecoNaoPermitido, match="rede interna"):
        await validar_endereco("https://api.exemplo.com", _resolvedor("93.184.216.34", "10.0.0.5"))


@pytest.mark.parametrize(
    "url",
    [
        "https://127.0.0.1/v1",
        "https://[::1]/v1",
        "https://169.254.169.254/latest/meta-data",
        "https://10.0.0.5:8443/v1",
    ],
)
async def test_ip_interno_digitado_direto_e_recusado_sem_consultar_dns(url: str) -> None:
    async def nao_deve_ser_chamado(host: str, porta: int) -> list[str]:
        raise AssertionError("o DNS não deveria ser consultado para IP literal")

    with pytest.raises(EnderecoNaoPermitido, match="rede interna"):
        await validar_endereco(url, nao_deve_ser_chamado)


async def test_ip_publico_digitado_direto_e_aceito() -> None:
    async def nao_deve_ser_chamado(host: str, porta: int) -> list[str]:
        raise AssertionError("o DNS não deveria ser consultado para IP literal")

    validado = await validar_endereco("https://93.184.216.34/v1", nao_deve_ser_chamado)

    assert validado.ip == "93.184.216.34"


async def test_nome_que_nao_resolve_e_recusado() -> None:
    with pytest.raises(EnderecoNaoPermitido, match="resolver"):
        await validar_endereco("https://api.exemplo.com", _resolvedor())


async def test_mensagem_de_erro_nao_ecoa_o_caminho_nem_a_query_do_endereco() -> None:
    url = "https://api.exemplo.com/v1?key=SEGREDO-NA-QUERY"

    with pytest.raises(EnderecoNaoPermitido) as erro:
        await validar_endereco(url, _resolvedor("127.0.0.1"))

    assert "SEGREDO-NA-QUERY" not in erro.value.mensagem
    assert "/v1" not in erro.value.mensagem


@pytest.mark.parametrize(
    "ip",
    [
        "64:ff9b::a9fe:a9fe",
        "2002:a9fe:a9fe::",
        "2002:7f00:1::",
        "::ffff:169.254.169.254",
    ],
)
async def test_ipv6_que_embute_ipv4_interno_e_faixas_especiais_sao_recusados(ip: str) -> None:
    """Revisão 8.5: NAT64, 6to4, IPv4 mapeado e CGNAT não podem ser tratados como públicos."""
    with pytest.raises(EnderecoNaoPermitido):
        await validar_endereco(f"https://[{ip}]/v1")
