# Loopstarter

¿Cómo sabe un agente cuándo terminó? Aquí tiene que pasar tres pruebas.
El ejercicio consiste en convertir títulos en fragmentos de URL (slugs).
Todo ocurre en memoria con ejemplos inventados. Solo necesitas Python 3.9+
y una terminal. Probado con Python 3.14.7. Sin instalaciones adicionales ni claves.

## Primera vuelta

Desde la carpeta del proyecto ejecuta cada línea por separado.

```sh
python3 loop.py
python3 loop.py --demo limite
python3 loop.py --demo veto
python3 -B -m unittest -v
```

Busca el campo final `fin` y luego lee `eventos` en orden.

* **aceptado**. El orquestador planifica y delega. El worker propone pasar a minúsculas y sustituir espacios por guiones. El motor ejecuta esas operaciones. El evaluador compara el resultado con tres respuestas fijas. Dos pasan y una falla. De `"  Hola   Mundo "` sale `--hola---mundo-`. El orquestador recibe la diferencia y pide normalizar. El worker añade `compactar` al inicio. Ahora sale `hola-mundo` y pasan las tres.
* **tokens**. La demo limita el presupuesto a 100. La segunda vuelta se abre pero su primera consulta no cabe. Quedan registrados el fallo y la última propuesta.
* **veto**. Se inyecta una propuesta de publicar y una persona simulada la rechaza. Ninguna operación publica contenido.

El programa devuelve código 0 al aceptar, 1 al detenerse sin aceptar y 2 si la configuración o los argumentos son inválidos. Las dos demos de parada devuelven 1 a propósito. Para guardar el estado usa `python3 loop.py > estado.json` con un nombre nuevo. Cada inicio parte de cero.

## Cambia un rol en cinco minutos

1. Ejecuta `python3 loop.py --config manual.json < respuestas.jsonl`. Verás las consultas y el resultado. Cada línea del archivo es una respuesta, en orden. Ambos roles usan el adaptador local `json`.
2. Copia `roles.json` a `prueba.json`. Dentro de `worker` cambia solo `"adaptador":"mock"` por `"adaptador":"json"`. El simulador integrado se queda a cargo del plan.
3. Ejecuta `python3 loop.py --config prueba.json`. Cuando aparezca la consulta, pega esta línea y pulsa Enter.

```json
{"accion":"probar","pasos":["compactar","minusculas","guiones"]}
```

Deberías ver 3/3 en una sola vuelta. Prueba invertir el orden de compactar y poner guiones. Observa el fallo antes de corregirlo.

4. Para dirigir tú el plan, devuelve el worker a `mock` y cambia el orquestador a `json`. Repite el comando y escribe `{"accion":"probar","tarea":"normalizar"}`. También puedes pedir `basica`. Para simular el veto desde cualquier rol escribe `{"accion":"publicar"}`.
5. Para adaptar otro sistema, prepara respuestas revisadas en el formato de `respuestas.jsonl`. El motor emite consultas por stderr con rol, objetivo, pasos previos, fallos y, para el worker, tarea. Lee una línea JSON por consulta desde stdin y entrega el estado por stdout. Acepta entre 1 y 8 pasos de la lista mostrada. Campos extra, claves repetidas, operaciones desconocidas o fin de entrada detienen el flujo. El evaluador permanece fijo. Para ampliar la prueba añade pares de entrada y salida a CASES en loop.py y actualiza las expectativas en test_loop.py.

## Decide cuánto intentar

En la copia de configuración cambia `limites.vueltas` a 1 con ambos roles en mock para ver la parada por vueltas. Prueba después `micro_usd` en 139 para parar antes del primer worker. Los límites admiten enteros desde cero y hasta 100 vueltas. El motor comprueba cada consulta antes de consumir su cuota, incluso si la respuesta acaba siendo inválida.

Una vuelta simulada usa 20 tokens del orquestador y 80 del worker. Con las tarifas inventadas de 3 y 1 microdólares por token suma 140 microdólares. Ajusta ambos valores por rol. Puedes ensayar un planificador más costoso y un ejecutor económico o invertirlos. Compara aciertos, vueltas y consumo. Cambiar tarifas solo afecta al presupuesto. Aquí no medimos calidad de modelos ni ahorro real.

## Traza para LoopTrace

```sh
python3 loop.py | python3 export_trace.py > traza.jsonl
```

Elige un nombre nuevo para evitar sobrescribir archivos. La demo produce 13 líneas. Cada evento lleva identificador, tarea, padre, rol, modelo ficticio, intento, fase, estado, tokens, costo en USD y hora UTC de exportación. Solo las consultas suman consumo, repartido artificialmente en dos mitades de entrada y salida. Todos llevan simulated=true. El estado failed indica evaluación fallida o cierre sin aceptación. Los IDs cambian en cada exportación. Se comprobó el formato local y sus sumas, queda pendiente la importación en LoopTrace.

## Alcance y privacidad

Frente al control de transacciones de AgentGate, aquí la pregunta es si una propuesta de desarrollo supera pruebas repetibles. Los adaptadores son simulación y entrada manual. No hay conexión a proveedores, comandos de modelos, facturación, aprobación humana real ni reanudación. Tres ejemplos no cubren todas las URL, acentos o signos de puntuación. El estado incluye casos y resultados. Usa datos sintéticos y archivos pequeños de confianza, sin secretos.

Licencia MIT en LICENSE. El borrador para LinkedIn está en LINKEDIN.md.
