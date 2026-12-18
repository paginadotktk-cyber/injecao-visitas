import datetime
import json
import random
import sys
import time
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

SHOP_DOMAIN = "9cj5bb-uw.myshopify.com"
API_VERSION = "2023-10"
CLIENT_ID = "869cd7c0c56019515aa943278950270c"
CLIENT_SECRET = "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"

BASE_AMOUNT = "179.90"
DOUBLE_AMOUNT = "259.80"

_token_cache = {"access_token": None, "expires_at": 0}


# ==========================================
# AUTENTICAÇÃO AUTOMÁTICA (CLIENT CREDENTIALS)
# ==========================================
def fetch_access_token():
    url = f"https://{SHOP_DOMAIN}/admin/oauth/access_token"
    body = urlencode(
        {
            "grant_type": "client_credentials",
            "client_id": CLIENT_ID,
            "client_secret": CLIENT_SECRET,
        }
    ).encode("utf-8")
    request = Request(
        url,
        data=body,
        method="POST",
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    try:
        with urlopen(request, timeout=30) as response:
            data = json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        print(
            "Erro Shopify ao gerar token:",
            error.code,
            error.read().decode("utf-8"),
        )
        sys.exit(1)
    except Exception as e:
        print(f"Erro de conexão ao gerar token: {e}")
        sys.exit(1)

    access_token = data.get("access_token")
    if not access_token:
        print("Resposta inesperada da Shopify (sem access_token):", data)
        sys.exit(1)

    expires_in = int(data.get("expires_in", 3600))
    margin = min(300, max(0, expires_in // 10))
    _token_cache["access_token"] = access_token
    _token_cache["expires_at"] = time.time() + expires_in - margin

    print(
        f"[{datetime.datetime.now().strftime('%H:%M:%S')}] "
        f"Token renovado (válido por ~{round(expires_in / 60)} min)."
    )
    sys.stdout.flush()
    return access_token


def get_valid_access_token(force_refresh=False):
    if (
        not force_refresh
        and _token_cache["access_token"]
        and time.time() < _token_cache["expires_at"]
    ):
        return _token_cache["access_token"]
    return fetch_access_token()


# ==========================================
# GERAÇÃO DE PERFIL AMERICANO COM ZIP VALIDADO
# ==========================================
def gerar_perfil_americano():
    locais_validos = [
        {"city": "New York", "province": "New York", "zip": "10001"},
        {"city": "Los Angeles", "province": "California", "zip": "90001"},
        {"city": "Chicago", "province": "Illinois", "zip": "60601"},
        {"city": "Houston", "province": "Texas", "zip": "77001"},
        {"city": "Miami", "province": "Florida", "zip": "33101"},
        {"city": "Atlanta", "province": "Georgia", "zip": "30301"},
        {"city": "Seattle", "province": "Washington", "zip": "98101"},
        {"city": "Denver", "province": "Colorado", "zip": "80201"},
        {"city": "Boston", "province": "Massachusetts", "zip": "02108"},
        {"city": "Las Vegas", "province": "Nevada", "zip": "89101"},
        {"city": "Orlando", "province": "Florida", "zip": "32801"},
        {"city": "Dallas", "province": "Texas", "zip": "75201"},
        {"city": "Phoenix", "province": "Arizona", "zip": "85001"},
        {"city": "San Francisco", "province": "California", "zip": "94101"},
        {"city": "Philadelphia", "province": "Pennsylvania", "zip": "19102"},
    ]

    try:
        req = Request(
            "https://randomuser.me/api/?nat=us", headers={"User-Agent": "Mozilla/5.0"}
        )
        with urlopen(req, timeout=10) as response:
            data = json.loads(response.read().decode("utf-8"))
            user = data["results"][0]

            primeiro_nome = user["name"]["first"]
            sobrenome = user["name"]["last"]

            dominios = [
                "gmail.com",
                "yahoo.com",
                "outlook.com",
                "hotmail.com",
                "icloud.com",
            ]
            email = f"{primeiro_nome.lower()}.{sobrenome.lower()}{random.randint(10, 999)}@{random.choice(dominios)}"

            local = random.choice(locais_validos)
            ruas = [
                "Main St",
                "Oak St",
                "Pine St",
                "Maple Ave",
                "Cedar Ln",
                "Washington St",
                "Park Ave",
                "Lakeview Dr",
            ]
            endereco = f"{random.randint(100, 9999)} {random.choice(ruas)}"

            area_codes = [
                "212",
                "310",
                "404",
                "305",
                "713",
                "206",
                "312",
                "702",
                "415",
                "617",
            ]
            telefone = f"+1{random.choice(area_codes)}{random.randint(200, 999)}{random.randint(1000, 9999)}"

            blocos_ip_eua = ["104", "107", "198", "64", "69", "50", "72", "73", "172"]
            ip_eua = f"{random.choice(blocos_ip_eua)}.{random.randint(10, 250)}.{random.randint(10, 250)}.{random.randint(10, 250)}"

            return {
                "first_name": primeiro_nome,
                "last_name": sobrenome,
                "email": email,
                "address1": endereco,
                "city": local["city"],
                "province": local["province"],
                "zip": local["zip"],
                "phone": telefone,
                "ip": ip_eua,
            }
    except Exception as e:
        print(f"Aviso: Usando fallback de dados ({e})")
        local = random.choice(locais_validos)
        n = random.randint(10000, 99999)
        return {
            "first_name": "James",
            "last_name": "Walker",
            "email": f"james.walker{n}@gmail.com",
            "address1": f"{random.randint(100, 999)} Main Street",
            "city": local["city"],
            "province": local["province"],
            "zip": local["zip"],
            "phone": "+12125550199",
            "ip": "104.12.5.5",
        }


# ==========================================
# CRIAÇÃO REST DA VENDA
# ==========================================
def rest_request(endpoint, payload, retry_on_401=True):
    access_token = get_valid_access_token()
    url = f"https://{SHOP_DOMAIN}/admin/api/{API_VERSION}/{endpoint}"
    body = json.dumps(payload).encode("utf-8")
    request = Request(
        url,
        data=body,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "X-Shopify-Access-Token": access_token,
        },
    )
    try:
        with urlopen(request, timeout=30) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        error_body = error.read().decode("utf-8")
        if error.code == 401 and retry_on_401:
            print("Token rejeitado (401). Gerando um novo e tentando novamente...")
            sys.stdout.flush()
            get_valid_access_token(force_refresh=True)
            return rest_request(endpoint, payload, retry_on_401=False)
        print("Erro Shopify:", error.code, error_body)
        return None
    except Exception as e:
        print(f"Erro de conexão com Shopify: {e}")
        return None


def create_paid_order():
    amount = DOUBLE_AMOUNT if random.random() < 0.2 else BASE_AMOUNT
    perfil = gerar_perfil_americano()

    payload = {
        "order": {
            "email": perfil["email"],
            "financial_status": "paid",
            "browser_ip": perfil["ip"],
            "line_items": [
                {
                    "title": "Men's 4-Piece Fragrance Set",
                    "quantity": 1,
                    "price": amount,
                    "requires_shipping": True,
                }
            ],
            "shipping_lines": [
                {
                    "title": "Free Shipping",
                    "price": "0.00",
                    "code": "Free Shipping",
                }
            ],
            "transactions": [
                {"kind": "sale", "status": "success", "amount": amount}
            ],
            "customer": {
                "first_name": perfil["first_name"],
                "last_name": perfil["last_name"],
                "email": perfil["email"],
                "phone": perfil["phone"],
            },
            "shipping_address": {
                "first_name": perfil["first_name"],
                "last_name": perfil["last_name"],
                "address1": perfil["address1"],
                "city": perfil["city"],
                "province": perfil["province"],
                "country": "US",
                "zip": perfil["zip"],
                "phone": perfil["phone"],
            },
        }
    }
    result = rest_request("orders.json", payload)
    if result and "order" in result:
        order = result["order"]
        nome_completo = f"{perfil['first_name']} {perfil['last_name']}"
        print(
            f"[{datetime.datetime.now().strftime('%H:%M:%S')}] Venda US gerada! | "
            f"Cliente: {nome_completo} ({perfil['province']} - {perfil['zip']}) | "
            f"Total: ${order.get('total_price')}"
        )
    else:
        print(
            f"[{datetime.datetime.now().strftime('%H:%M:%S')}] Falha ao registrar venda na Shopify."
        )


# ==========================================
# CÁLCULO DE INTERVALO (+40% FATURAMENTO)
# ==========================================
def calcular_intervalo_vendas():
    agora = datetime.datetime.now()
    hora_atual = agora.hour
    dia_semana = agora.weekday()

    if 8 <= hora_atual <= 10 or 17 <= hora_atual <= 19:
        intervalo = random.randint(570, 855)      # ~9,5 a 14,2 min
    elif 11 <= hora_atual <= 16:
        intervalo = random.randint(1430, 2000)    # ~23,8 a 33,3 min
    else:
        intervalo = random.randint(3570, 4640)    # ~59,5 a 77,3 min

    if dia_semana >= 5:
        intervalo = int(intervalo * 0.77)

    return intervalo


def main():
    print("=== INICIANDO GERADOR DE VENDAS US (+40% | CEP VALIDADO) ===")
    sys.stdout.flush()
    get_valid_access_token()

    start_time = time.time()
    max_duration = (3 * 3600) + (50 * 60)

    while (time.time() - start_time) < max_duration:
        try:
            print(
                f"[{datetime.datetime.now().strftime('%H:%M:%S')}] Tentando gerar venda..."
            )
            sys.stdout.flush()
            create_paid_order()
        except Exception as e:
            print(
                f"[{datetime.datetime.now().strftime('%H:%M:%S')}] ERRO CRÍTICO no ciclo: {e}"
            )
            sys.stdout.flush()

        intervalo = calcular_intervalo_vendas()
        tempo_restante = max_duration - (time.time() - start_time)

        if intervalo > tempo_restante:
            print(
                "-> O tempo restante da máquina não cobre o próximo intervalo. Encerrando ciclo atual."
            )
            sys.stdout.flush()
            break

        print(f"-> Próxima venda sairá em {round(intervalo / 60, 1)} minutos...\n")
        sys.stdout.flush()
        time.sleep(intervalo)

    print(
        f"[{datetime.datetime.now().strftime('%H:%M:%S')}] Máquina reiniciada com sucesso. Aguardando novo acionamento do GitHub Actions."
    )


if __name__ == "__main__":
    main()
