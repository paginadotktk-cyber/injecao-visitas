import datetime
import hashlib
import hmac
import json
import os
import random
import secrets
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlencode, urlparse
from urllib.request import Request, urlopen

SHOP_DOMAIN = os.environ.get("SHOP_DOMAIN", "8tgm0b-p3.myshopify.com")
API_VERSION = "2023-10"
CLIENT_ID = os.environ.get("SHOPIFY_CLIENT_ID", "d679b3a4b55f5f57b4518c851e7f15d3")
CLIENT_SECRET = os.environ.get("SHOPIFY_CLIENT_SECRET", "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")
REDIRECT_URI = "http://localhost:8000/callback"
SCOPES = "write_orders,read_products"
OUTPUT_FILE = ".shopify_offline_token.json"

BASE_AMOUNT = "179.90"
DOUBLE_AMOUNT = "259.80"

# ==========================================
# BLOCO DE AUTENTICAÇÃO
# ==========================================
class CallbackHandler(BaseHTTPRequestHandler):
    server_version = "ShopifyOAuthLocal/1.0"

    def do_GET(self):
        parsed_url = urlparse(self.path)
        params = parse_qs(parsed_url.query)
        if parsed_url.path != "/callback":
            self.send_response(404)
            self.end_headers()
            return
        self.server.callback_params = params
        message = (
            "Autorizacao recebida com sucesso! Feche esta aba."
            if "code" in params
            else "Erro na autorizacao."
        )
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(f"<html><body><h2>{message}</h2></body></html>".encode("utf-8"))
        threading.Thread(target=self.server.shutdown, daemon=True).start()

    def log_message(self, format, *args):
        return


def validate_hmac(params, client_secret):
    received_hmac = params.get("hmac", [""])[0]
    if not received_hmac:
        return False
    pairs = [
        f"{k}={v}"
        for k in sorted(params)
        if k not in ("hmac", "signature")
        for v in params[k]
    ]
    digest = hmac.new(
        client_secret.encode("utf-8"), "&".join(pairs).encode("utf-8"), hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(digest, received_hmac)


def exchange_code_for_token(code, client_secret):
    url = f"https://{SHOP_DOMAIN}/admin/oauth/access_token"
    body = json.dumps(
        {
            "client_id": CLIENT_ID,
            "client_secret": client_secret,
            "code": code,
            "expiring": False,
        }
    ).encode("utf-8")
    request = Request(
        url, data=body, method="POST", headers={"Content-Type": "application/json"}
    )
    try:
        with urlopen(request, timeout=30) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        print("Erro Shopify:", error.read().decode("utf-8"))
        sys.exit(1)


def get_or_create_offline_token():
    env_token = os.environ.get("SHOPIFY_ACCESS_TOKEN")
    if env_token:
        return env_token

    if os.path.exists(OUTPUT_FILE):
        try:
            with open(OUTPUT_FILE, "r", encoding="utf-8") as file:
                data = json.load(file)
                if "access_token" in data:
                    return data["access_token"]
        except Exception:
            pass

    if os.environ.get("GITHUB_ACTIONS") == "true":
        print("ERRO: Token não encontrado no GitHub Actions.")
        sys.exit(1)

    state = secrets.token_urlsafe(24)
    auth_url = f"https://{SHOP_DOMAIN}/admin/oauth/authorize?" + urlencode(
        {
            "client_id": CLIENT_ID,
            "scope": SCOPES,
            "redirect_uri": REDIRECT_URI,
            "state": state,
        }
    )
    server = HTTPServer(("localhost", 8000), CallbackHandler)
    server.expected_state = state
    server.callback_params = None
    webbrowser.open(auth_url)
    server.serve_forever()
    params = server.callback_params or {}
    token_response = exchange_code_for_token(params["code"][0], CLIENT_SECRET)
    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        json.dump(token_response, file, indent=2)
    return token_response.get("access_token")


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
def rest_request(access_token, endpoint, payload):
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
        print("Erro Shopify:", error.read().decode("utf-8"))
        return None
    except Exception as e:
        print(f"Erro de conexão com Shopify: {e}")
        return None


def create_paid_order(access_token):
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
    result = rest_request(access_token, "orders.json", payload)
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

    # Intervalos reduzidos proporcionalmente (÷ 1.4) para +40% de volume/faturamento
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
    access_token = get_or_create_offline_token()

    start_time = time.time()
    # 3h50min para encerrar antes do próximo ciclo de 4h do GitHub Actions
    max_duration = (3 * 3600) + (50 * 60)

    while (time.time() - start_time) < max_duration:
        try:
            print(
                f"[{datetime.datetime.now().strftime('%H:%M:%S')}] Tentando gerar venda..."
            )
            sys.stdout.flush()
            create_paid_order(access_token)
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
