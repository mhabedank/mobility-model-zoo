# Resources

What the project can use, as of 2026-12-20. The cost order is a rule of the [constitution](../.specify/memory/constitution.md) ("Resources & Cost Discipline"): local compute first, then pay-per-use with a hard spending limit.

| Resource | Used for |
|---|---|
| DGX Spark, 128 GB unified memory | teacher runs, data generation, training, quality evaluation |
| OpenRouter account, pay-per-use | models that are not available locally |
| GitHub CI runners | unit tests, simulated microcontroller boards, emulated ESP32 boards |
| Hardware-in-the-loop bench: ESP8266, ESP32 family, RP2040/RP2350, STM32F446, nRF52840 | measurements on real boards, on a self-hosted runner when one is registered |
| Claude subscription | development assistance only, never labeling, data generation or evaluation (Principle XI) |

Development hardware is not target hardware: the budgets of a task are measured on the reference hardware that its task document names. How to reach the Spark: `SPARK_HOST` in `.env` ([credentials](credentials.md)).
