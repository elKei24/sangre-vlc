import datetime as dt
import ssl
import urllib.error
import urllib.request

import scrape

PAGE = """<p class="subtitulo2">Viernes, 2 de enero</p><table>
<tr><td class="textotabla2sincursor poblacion"><b class="d-lg-none">Población: </b>POBLA DE VALLBONA, LA
</td><td class="textotabla2sincursor ubicacion"><b class="d-lg-none">Ubicación: </b>LA POBLA-CENTRO SOCIAL, C/SENYERA 31
</td><td class="textotabla2sincursor horario"><b class="d-lg-none">Horario: </b>17:00-20:30
</td></tr>
<tr><td class="textotabla2sincursor poblacion"><b class="d-lg-none">Población: </b>BARXETA
</td><td class="textotabla2sincursor ubicacion"><b class="d-lg-none">Ubicación: </b>SUSPENDIDO - BARXETA
</td><td class="textotabla2sincursor horario"><b class="d-lg-none">Horario: </b>-
</td></tr></table>"""

rows = list(scrape.parse(PAGE, dt.date(2026, 11, 4)))
assert rows == [(dt.date(2027, 1, 2), "POBLA DE VALLBONA, LA", "LA POBLA-CENTRO SOCIAL, C/SENYERA 31", "17:00-20:30")], rows
assert list(scrape.queries("LA POBLA-CENTRO SOCIAL, C/SENYERA 31")) == ["C/SENYERA 31", "CENTRO SOCIAL", "C/SENYERA"]
assert list(scrape.queries("VALENCIA - AUTORIDAD PORTUARIA (SOLO EMPLEADOS) ANTESALA SALÓN DE ACTOS (PLANTA BAJA), AVDA MUELLE DEL TURIA S/N - FASE III")) == [
    "AVDA MUELLE DEL TURIA", "AUTORIDAD PORTUARIA"]
assert scrape.street("AGOST-CENTRO SOCIAL, GIMNASIO, AVDA. CONSELL PAIS VALENCIÀ, 16-18") == "AVDA. CONSELL PAIS VALENCIÀ, 16-18"
assert scrape.venue("ALICANTE-C.S.LOS ÁNGELES, GIMNASIO MATRONA, C/ LINARES, 9") == "CENTRO DE SALUD LOS ÁNGELES"
assert scrape.venue("ALCOI-CIP FP BATOI SALÓN DE ACTOS, C/ SOCIEDAD UNIÓN MUSICAL, 8") == "CIP FP BATOI"
assert list(scrape.queries("VILA-REAL-PAMESA CERÁMICA (Solo Empleados), CL. PINA DE MONTALGRAO, 2 (CTRA. ONDA)", "VILA-REAL")) == [
    "CL. PINA DE MONTALGRAO, 2", "PAMESA CERÁMICA", "CL. PINA DE MONTALGRAO"]
assert scrape.venue("ALTEA - CIM, SALA 2, C/ MARINA BAIXA, 6") == "CIM"
assert scrape.street("BIAR-CASA DE CULTURA, PLANTA BAJA, PLAZA DEL CONVENTO") == "PLAZA DEL CONVENTO"
assert scrape.town_name("ALMASSORA/ALMAZORA") == "ALMASSORA"
assert scrape.town_name("ALCUDIA, L'") == "L'ALCUDIA"
assert scrape.town_name("VILA JOIOSA (LA)") == "LA VILA JOIOSA"
assert scrape.matches("AVD. MEDITERRÁNEO, 2", "Centre de Salut Moncada Avinguda de la Mediterrània") == 1
assert scrape.matches("C/ SAN JUAN DE RIBERA, 6", "S.S. Juan XXIII") == 0.5
assert scrape.matches("MONCADA", "Montcada / Moncada") == 1


# get() retries dropped connections with back-off, but not a plain client error.
class _Response:
    def __init__(self, body):
        self.body = body

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        pass

    def read(self):
        return self.body


calls, waits = [], []


def _flaky_urlopen(req, timeout):
    calls.append(req.full_url)
    if len(calls) < 3:
        raise urllib.error.URLError(ssl.SSLEOFError("EOF occurred in violation of protocol"))
    return _Response(b"ok")


def _not_found(req, timeout):
    calls.append(req.full_url)
    raise urllib.error.HTTPError(req.full_url, 404, "Not Found", {}, None)


real_urlopen, real_sleep = urllib.request.urlopen, scrape.time.sleep
urllib.request.urlopen, scrape.time.sleep = _flaky_urlopen, waits.append
try:
    assert scrape.get("https://example.org/") == "ok" and len(calls) == 3 and waits == [5, 10], (calls, waits)
    calls.clear()
    urllib.request.urlopen = _not_found
    try:
        scrape.get("https://example.org/")
        assert False, "404 must not be retried"
    except urllib.error.HTTPError:
        assert len(calls) == 1, calls
finally:
    urllib.request.urlopen, scrape.time.sleep = real_urlopen, real_sleep
print("ok")
