# SPEC — nariz-supersonica (vídeo corto Reox Lab)

- **Publicación:** lunes 24 de mayo de 2027, 19:00 CST (primer hueco
  libre lun–sáb tras la serie Algoritmos en Morelia), 5 redes (Facebook
  en la Página «Reox Lab», Instagram, Threads, YouTube, X) + TikTok en
  tanda posterior. Aprobado por Francisco el 2026-12-15 21:55 («Openfoam»).
- **Fuente interna:** reel ashancduk Dg-sRk4lDjk (CFD supersónico nariz
  puntiaguda vs roma). Sin leyenda de crédito en vídeo ni textos.
- **Hashtag #cfd** por vídeo de fluidos.

## Concepto

Mismo cuerpo, dos narices, flujo supersónico: la puntiaguda genera una
onda de choque oblicua pegada y la roma un choque desprendido con zona
subsónica delante. Se mide qué cuesta cada una en arrastre y presión de
estancamiento.

## Simulación (OpenFOAM en HAL)

- rhoCentralFoam axisimétrico o 2D, Mach supersónico declarado (p. ej.
  2,0), misma malla base y misma escala de color para ambos casos.
- Cifras medidas: coeficiente de arrastre de cada nariz, ángulo de la
  onda oblicua contra la teoría θ-β-Mach, distancia de desprendimiento
  del choque en la roma. Nada copiado del reel.
- Inspección previa con ParaFoam/ParaView (receta
  ~/workspace/reoxlab/parafoam-flujo-cfd.md) y toma breve opcional
  «solver por dentro» en el núcleo técnico. Conservar el último tiempo.
- Flujo en movimiento: partículas o frente de choque avanzando, no
  campos estáticos solos.

## Formato (esqueleto maestro §2.3)

- 45,0 s, 1080×1920, 30 fps, español, unidades SI. Logo v2 en cabecera;
  pastilla «Modelado con OpenFOAM». Tema musical propio CC0 por slug.
- Gancho con promesa, bucle abierto al entrar al contraste, fragmento
  de código fijo 1–6 líneas (controlDict/frontera) + malla visible.
- Una cifra por plano; tarjeta de suscripción solo al final.
- Toda función comentada en español.

## Repos y verificación

- Gitea privado fpena/nariz-supersonica + GitHub público
  reoxlab/nariz-supersonica, rama dev.
- Verificación completa antes de programar; FB/YT/X se programan 28
  días antes (19 abr 2027 19:00/19:15), FB siempre Página «Reox Lab»,
  YT @reoxlab, X ≤280 caracteres con #cfd.
