"""Loopstarter. Solo transforma cadenas con operaciones conocidas."""
import argparse
import json
from pathlib import Path

DEFAULT = Path(__file__).with_name("roles.json")
CASES = [("Mi App", "mi-app"), ("  Hola   Mundo ", "hola-mundo"), ("API", "api")]
OPS = {"minusculas": str.lower, "guiones": lambda s: s.replace(" ", "-"),
       "compactar": lambda s: " ".join(s.split())}


def require(condition):
    if not condition:
        raise ValueError("Contrato inválido")


def fields(obj, names):
    require(type(obj) is dict and set(obj) == set(names.split()))


def unique(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs))
    return result


def parse(raw):
    return json.loads(raw, object_pairs_hook=unique)


def validate(config):
    fields(config, "orquestador worker limites")
    limits = config["limites"]
    fields(limits, "vueltas tokens micro_usd")
    require(all(type(n) is int and n >= 0 for n in limits.values()))
    require(limits["vueltas"] <= 100)
    for role in ("orquestador", "worker"):
        spec = config[role]
        fields(spec, "adaptador tokens micro_usd_por_token")
        require(spec["adaptador"] in ("mock", "json"))
        for key in ("tokens", "micro_usd_por_token"):
            require(type(spec[key]) is int and spec[key] >= 0)


def plan(request):
    if request["fallos"]:
        return {"accion": "probar", "tarea": "normalizar"}
    return {"accion": "probar", "tarea": "basica"}


def worker(request):
    ops = ["minusculas", "guiones"]
    if request["tarea"] == "normalizar":
        ops.insert(0, "compactar")
    return {"accion": "probar", "pasos": ops}


def adapter(spec, mock, request, reader):
    if spec["adaptador"] == "mock":
        return mock(request)
    return parse(reader(json.dumps(request, ensure_ascii=True)))


def evaluate(steps):
    failures = []
    for original, expected in CASES:
        value = original
        for op in steps:
            value = OPS[op](value)
        if value != expected:
            failures.append(dict(entrada=original, esperado=expected, obtenido=value))
    return failures


def run(config, reader=input):
    validate(config)
    state = dict(vuelta=0, tokens=0, micro_usd=0, pasos=[], fallos=[], eventos=[])

    def event(stage, **data):
        state["eventos"].append(dict(vuelta=state["vuelta"], fase=stage, **data))

    def stop(reason):
        state["fin"] = reason
        event("detener", motivo=reason)
        return state

    limits = config["limites"]
    while state["vuelta"] < limits["vueltas"]:
        state["vuelta"] += 1
        request = dict(objetivo="Crear slug", pasos=state["pasos"], fallos=state["fallos"])
        for role, mock in (("orquestador", plan), ("worker", worker)):
            spec = config[role]
            tokens = spec["tokens"]
            cost = tokens * spec["micro_usd_por_token"]
            if state["tokens"] + tokens > limits["tokens"]:
                return stop("tokens")
            if state["micro_usd"] + cost > limits["micro_usd"]:
                return stop("costo")
            state["tokens"] += tokens
            state["micro_usd"] += cost
            event("consulta", rol=role, adaptador=spec["adaptador"], tokens=tokens, micro_usd=cost)
            try:
                answer = adapter(spec, mock, dict(request, rol=role), reader)
                require(type(answer) is dict)
                if answer.get("accion") == "publicar":
                    event("veto_humano_simulado", rol=role)
                    return stop("veto")
                if role == "orquestador":
                    fields(answer, "accion tarea")
                    require(answer["accion"] == "probar")
                    require(answer["tarea"] in ("basica", "normalizar"))
                    request["tarea"] = answer["tarea"]
                    event("corregir" if state["fallos"] else "planificar", tarea=request["tarea"])
                    event("delegar", destino="worker")
                else:
                    fields(answer, "accion pasos")
                    steps = answer["pasos"]
                    require(answer["accion"] == "probar")
                    require(type(steps) is list and 1 <= len(steps) <= 8)
                    require(all(type(s) is str and s in OPS for s in steps))
            except (ValueError, EOFError, RecursionError):
                return stop("respuesta_invalida")
        state["pasos"] = steps
        event("ejecutar", pasos=steps)
        state["fallos"] = evaluate(steps)
        event("evaluar", total=len(CASES), aciertos=len(CASES)-len(state["fallos"]),
              fallos=state["fallos"])
        if not state["fallos"]:
            return stop("aceptado")
    return stop("vueltas")


def main():
    parser = argparse.ArgumentParser(description="Prueba reglas para crear slugs")
    parser.add_argument("--config", type=Path, default=DEFAULT)
    parser.add_argument("--demo", choices=["normal", "limite", "veto"], default="normal")
    args = parser.parse_args()
    try:
        config = parse(args.config.read_text(encoding="utf8"))
        validate(config)
    except (ValueError, OSError, RecursionError):
        parser.error("Revisa el archivo de configuración y sus campos")
    if args.demo == "limite":
        config["limites"]["tokens"] = min(config["limites"]["tokens"], 100)
    if args.demo == "veto":
        config["orquestador"]["adaptador"] = "json"
        result = run(config, lambda _: '{"accion":"publicar"}')
    else:
        import sys

        def read(prompt):
            print(prompt, file=sys.stderr)
            return input()

        result = run(config, read)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["fin"] == "aceptado" else 1


if __name__ == "__main__":
    raise SystemExit(main())
