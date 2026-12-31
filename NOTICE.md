# Components

Caldera Phoenix is an independent Windows companion. The launcher, profiles, measurements and synthetic benchmark target [yassinsolim/caldera](https://github.com/yassinsolim/caldera/tree/bde86b041fc8f2fafcd383c5c481438c35274101). Caldera is a separate project by Jesús Gulfo. See the [Caldera license](https://github.com/yassinsolim/caldera/blob/bde86b041fc8f2fafcd383c5c481438c35274101/LICENSE) and the notices in its source distribution.

The [Caldera model pack](https://huggingface.co/yassinsolim/Qwen4-35B-A3B-Caldera/tree/de932e8ec844d1f9bafbe58a927ca2dcc5096db8), [Qwen4 model](https://huggingface.co/Qwen/Qwen4-35B-A3B), DFlash 2 drafter, HIP runtime and Python dependencies are supplied separately under their respective terms. This repository ships no model weights, engine binaries or third-party runtime files. The experimental [source patch](compact/README.md) includes Caldera source excerpts and modifications against the pinned revision above. See the [upstream MIT license](compact/LICENSE), [third-party notices](compact/THIRD_PARTY_LICENSES) and [provenance](compact/provenance.json). The default Windows launcher runs the original engine.

## 3.0.1 comparisons

The additional measurements reference [Tempest 435cc30](https://github.com/rimuwu1/tempest/tree/435cc3041a179108574d5ada60ee7a887d11a545) and [Caldera 283c0b8](https://github.com/yassinsolim/caldera/tree/283c0b86fdce5afae9939138094f84882e63739e). Those builds and their runtime files are separate. The original Caldera patch and its notices remain in the compact folder. The example conversations, test papers and scoring data in 3.0.1 are synthetic. The measured replies in study.json came from the local model.
