<p align="center">
  <img src="die/die.svg" alt="noble6 as a chip floorplan: toffee is the CPU cluster, strand the memory fabric, strand-blur the shader array, resona the audio DSP, canon the I/O hub, nura the boot ROM, ember power and thermal, batman the PMIC, orange the render engine. Blocks pushed to in the last two weeks are powered, the rest are clock gated." width="860">
</p>

<p align="center"><sub>A die shot of what I'm working on. Blocks I pushed to in the last 14 days are powered, the rest are clock gated. It refabs itself every day (<code>die/gen.py</code>).</sub></p>

| block | repo | |
|---|---|---|
| CPU cluster | [toffee](https://github.com/noble6/toffee_kernel_xiaomi_ruan) | Linux 6.6 kernel for the Redmi Pad Pro 5G / POCO Pad 5G |
| memory fabric | [strand](https://github.com/noble6/strand) | memory and smoothness engine for ruan |
| shader array | [strand-blur](https://github.com/noble6/strand-blur) | a SurfaceFlinger blur that reuses its work |
| audio DSP | [resona](https://github.com/noble6/resona) | spatial audio and EQ for PipeWire, also [on Android](https://github.com/noble6/resona-android) |
| I/O hub | [canon-universal-driver](https://github.com/noble6/canon-universal-driver) | open CUPS driver for Canon PIXMA/MAXIFY inkjets |
| boot ROM | [nura-ruan](https://github.com/noble6/nura-ruan) | mainline Linux and postmarketOS on ruan |
| power / thermal | [ember-radeon](https://github.com/noble6/ember-radeon) | AMD Radeon control center for Linux |
| render engine | [Orange-GameEngine](https://github.com/noble6/Orange-GameEngine) | a game engine built for speed |
| PMIC | [BATman](https://github.com/noble6/BATman) | battery monitor for Arch |
