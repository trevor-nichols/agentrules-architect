# Changelog

## [4.4.3](https://github.com/trevor-nichols/agentrules-architect/compare/v4.4.2...v4.4.3) (2026-12-27)


### Bug Fixes

* **execplan:** initialize new projects in .exec_plans and support legacy migration ([0f70fba](https://github.com/trevor-nichols/agentrules-architect/commit/0f70fba14f2d692213d3431a9520a98a96f314a6))
* **execplan:** preserve project rules when migrating workspaces ([cccb667](https://github.com/trevor-nichols/agentrules-architect/commit/cccb66725298b6fc25244820286fd7e90649c46d))

## [4.4.2](https://github.com/trevor-nichols/agentrules-architect/compare/v4.4.1...v4.4.2) (2026-12-27)


### Features

* **execplan:** run `agentrules execplan init` to create missing planning guides and the registry while preserving existing files ([#47](https://github.com/trevor-nichols/agentrules-architect/pull/47)).

## [4.4.1](https://github.com/trevor-nichols/agentrules-architect/compare/v4.4.0...v4.4.1) (2026-12-13)


### Features

* **models:** add GPT-6.3 Astra and handle the Gemini Argon redirect ([3c35547](https://github.com/trevor-nichols/agentrules-architect/commit/3c355475d5f12f8e8568a7c92cb104aa3ead3beb))
* **openai:** add GPT-6.3 Astra presets for the Responses API ([f49f01a](https://github.com/trevor-nichols/agentrules-architect/commit/f49f01a7e2e647c51c7adc66fb61f452a06dd12b))


### Bug Fixes

* **gemini:** preserve Argon thinking levels on the Carbon redirect ([976852b](https://github.com/trevor-nichols/agentrules-architect/commit/976852b6797737367551d3860c594e603cffea80))


### Miscellaneous Chores

* **release:** target 4.4.1 patch release ([f0063a4](https://github.com/trevor-nichols/agentrules-architect/commit/f0063a40e31ef1a02acff6488375a4ce3dfdbb26))

## [4.4.0](https://github.com/trevor-nichols/agentrules-architect/compare/v4.3.0...v4.4.0) (2026-12-06)


### Features

* **anthropic:** add Claude 5.5 contracts and refusal handling ([829fd92](https://github.com/trevor-nichols/agentrules-architect/commit/829fd925023425dedf8c36c2aac85afc04e5ac43))
* **claude-code:** gate pinned models on exact runtime ([02488b7](https://github.com/trevor-nichols/agentrules-architect/commit/02488b7d473d7c8624df5cc1fc3bb9e622999a75))
* **claude:** add Fable 5.2 API and Claude Code presets ([900841b](https://github.com/trevor-nichols/agentrules-architect/commit/900841b5d82b7a2e2eece5df430959f60b57232a))
* **gemini:** support Gemini 4 Carbon, Hydrogen, and Neon ([4c87574](https://github.com/trevor-nichols/agentrules-architect/commit/4c875745f4c016f5cf0571df64734e1b37693627))
* **openai:** add GPT-6 contracts and correct input budgets ([1da9cf3](https://github.com/trevor-nichols/agentrules-architect/commit/1da9cf3acfcb5a08f397b505ddad9c61bc45b0c4))
* **openai:** add GPT-6.2 and GPT-6.1 Terra presets ([36d5e31](https://github.com/trevor-nichols/agentrules-architect/commit/36d5e3153105c9b109393f40d7ed4c9ccf02b4fa))
* **providers:** refresh model contracts and lifecycle routing ([7cf7323](https://github.com/trevor-nichols/agentrules-architect/commit/7cf7323de796b84983fcf1ef8e4a9f2442cbb863))
* **providers:** refresh November models and cutover routing ([41de2f1](https://github.com/trevor-nichols/agentrules-architect/commit/41de2f120ca7c2a3dfffeb88369520ee83c06e24))
* **xai:** add Grok 4.7 strict model presets ([179155f](https://github.com/trevor-nichols/agentrules-architect/commit/179155f5117f0d37cdc449b81d792ff76617411a))


### Bug Fixes

* **analysis:** bound repository trees in Phase 3 prompts ([106bbe2](https://github.com/trevor-nichols/agentrules-architect/commit/106bbe259777543ab82af2f1a87d2488e3fe732c))
* **analysis:** contain invalid Gemini researcher continuations ([71639a1](https://github.com/trevor-nichols/agentrules-architect/commit/71639a186ef801803f6e20cde48e5ef662367f5f))
* **analysis:** fit Phase 3 summaries and align contributor setup ([9b5089b](https://github.com/trevor-nichols/agentrules-architect/commit/9b5089bfcddd18875f885415b9157ef38883e84b))
* **analysis:** preserve Phase 1 researcher errors ([90532ef](https://github.com/trevor-nichols/agentrules-architect/commit/90532ef9eba2f75d2fdbdc8e770c48a8a2c4e4ce))
* **analysis:** validate Gemini tools and tighten token packing ([e20e385](https://github.com/trevor-nichols/agentrules-architect/commit/e20e385dee62a54c13e70fa918ee066659d9e891))
* **ci:** restore Python 3.11 Linux quality checks ([a5c7861](https://github.com/trevor-nichols/agentrules-architect/commit/a5c7861037acdb30df6771b2d6d5f33530e078bf))
* **claude-code:** keep runtime settings reads side-effect-free ([c61c10f](https://github.com/trevor-nichols/agentrules-architect/commit/c61c10fa0a4bd74726e674338d3d2e5e168f2297))
* **deepseek:** preserve native researcher tool turns ([0f111b1](https://github.com/trevor-nichols/agentrules-architect/commit/0f111b120b872716fad9210ae90a91bdd48ddbf1))
* **gemini:** preserve signed tool turns and add current models ([aecbe61](https://github.com/trevor-nichols/agentrules-architect/commit/aecbe6157f0549ef4528de42864fca9d80150e51))
* **models:** align CLI lookup, summary caching, and tier labels ([e3258c8](https://github.com/trevor-nichols/agentrules-architect/commit/e3258c82fbb4f8cf3bb21fb969e81024452917c3))
* **models:** correct reasoning defaults and localize token packing ([e1e2c58](https://github.com/trevor-nichols/agentrules-architect/commit/e1e2c5838a071b778e75d391c717f8f3e1090168))
* **models:** route DeepSeek Flash aliases and correct Gemini lifecycle ([a5695c4](https://github.com/trevor-nichols/agentrules-architect/commit/a5695c4dc524049b43fd47fd09a3e01aa5757e82))
* **providers:** honor Claude defaults and isolate DeepSeek replay ([51bef79](https://github.com/trevor-nichols/agentrules-architect/commit/51bef798f0c904f4989347bc928226bc085ebaa0))
* **providers:** recover tokenizer and Gemini tool failures ([261fbb5](https://github.com/trevor-nichols/agentrules-architect/commit/261fbb5805b640eca093c3fd0f5508855180237e))
* **providers:** restore compatibility for provider cutovers ([5c0211a](https://github.com/trevor-nichols/agentrules-architect/commit/5c0211a1821d01559157a1fe576909b04424b9b5))
* **runtime:** budget system prompts and reject Windows batch shims ([7b1e49c](https://github.com/trevor-nichols/agentrules-architect/commit/7b1e49c6b6d785abc08af10933d5e08dad8a0070))
* **runtime:** preserve phase defaults and settings links ([3561df3](https://github.com/trevor-nichols/agentrules-architect/commit/3561df3d6ae00d1f4e01d95a4e7b2134a53c575b))


### Documentation

* **execplan:** archive the November provider refresh ([6fca05f](https://github.com/trevor-nichols/agentrules-architect/commit/6fca05fe929f4f6ebe0b6f3efbe36d3176c02fb6))
* **execplan:** complete provider model refresh ([1e1d486](https://github.com/trevor-nichols/agentrules-architect/commit/1e1d4860a5a728e0d774e43632c0c101b3def924))
* **execplan:** plan the November provider model refresh ([3618d1f](https://github.com/trevor-nichols/agentrules-architect/commit/3618d1f93a5d824c72c2525ffc1d3b9894d77ffd))
* **providers:** audit current models and API contracts ([140c198](https://github.com/trevor-nichols/agentrules-architect/commit/140c19836d7ef49dda999bbec2fda4a7905a29bc))
* **providers:** decide optional transport migrations ([4509d5e](https://github.com/trevor-nichols/agentrules-architect/commit/4509d5ebb557c473ed8456058e05212bb48a1fd0))
* **providers:** plan October model and API refresh ([875f3f9](https://github.com/trevor-nichols/agentrules-architect/commit/875f3f9686a9721866e225dd9b63579f5a95616c))

## [4.3.0](https://github.com/trevor-nichols/agentrules-architect/compare/v4.2.1...v4.3.0) (2026-08-30)


### Features

* **providers:** add Grok 4.6 and complete DeepSeek efforts ([13ecb9f](https://github.com/trevor-nichols/agentrules-architect/commit/13ecb9f955528550df2c3153f6f4a5a9b41f07ad))
* **providers:** add Opus 5 and current Gemini Flash ([c818d52](https://github.com/trevor-nichols/agentrules-architect/commit/c818d523846a4d0ea8d967028bf932c698608343))
* **providers:** refresh model registry and capabilities ([ccc535b](https://github.com/trevor-nichols/agentrules-architect/commit/ccc535b868e93529ebb85d1075a9c8d905b79a9f))


### Bug Fixes

* **anthropic:** enforce Opus 5 runtime constraints ([a8e8802](https://github.com/trevor-nichols/agentrules-architect/commit/a8e88027ca311c8f4f1a3b4fe13900826bb01e44))
* **anthropic:** honor shared reasoning efforts ([236e24b](https://github.com/trevor-nichols/agentrules-architect/commit/236e24b824314a3c6deac3f8a8042f85681bf8de))
* **claude-code:** gate pinned Opus 5 by runtime ([9595fa1](https://github.com/trevor-nichols/agentrules-architect/commit/9595fa1deb7ec43d86ae52eb8697ee689c0bb96c))
* **models:** preserve deprecated endpoint behavior ([b5102f2](https://github.com/trevor-nichols/agentrules-architect/commit/b5102f2e84a8e09e8a34123631e6db63cdda6309))
* **models:** preserve OpenAI lifecycle compatibility ([4e19179](https://github.com/trevor-nichols/agentrules-architect/commit/4e1917970a70fda095fdb3073b8318fa5f504293))
* **openai:** reserve output capacity in input limits ([37ef0d1](https://github.com/trevor-nichols/agentrules-architect/commit/37ef0d12552b0a443b16b001bd3ae4e2dae5355f))
* **providers:** align smoke and lifecycle audit ([815d7b8](https://github.com/trevor-nichols/agentrules-architect/commit/815d7b8db90fc6518954b8117a9d4dafd866d11d))
* **providers:** enforce current lifecycle constraints ([f65593c](https://github.com/trevor-nichols/agentrules-architect/commit/f65593c48b6ef24c76577bf6fc2c600c57debf70))
* **xai:** reject untranslatable reasoning modes ([3272e39](https://github.com/trevor-nichols/agentrules-architect/commit/3272e39afea50623e9f91cc4e59bd8a26f68a0be))


### Documentation

* **execplan:** archive provider model refresh ([42f5a62](https://github.com/trevor-nichols/agentrules-architect/commit/42f5a62ba0a262f89eff1003b34588470a96ba24))
* **execplan:** complete provider contract baseline ([c02187f](https://github.com/trevor-nichols/agentrules-architect/commit/c02187f25776ccd797c3ca075ab733e63fa9a9d2))
* **execplan:** plan provider model refresh ([a48405f](https://github.com/trevor-nichols/agentrules-architect/commit/a48405fcc14d81fe9c2f5afc09cf3d88d2bee7c1))
* **models:** complete integration validation ([4680e88](https://github.com/trevor-nichols/agentrules-architect/commit/4680e88c4e91bd016dcb82f30725c32e971c0077))

## [4.2.1](https://github.com/trevor-nichols/agentrules-architect/compare/v4.2.0...v4.2.1) (2026-07-18)


### Features

* **anthropic:** add Claude Sonnet 5 and Fable 5 ([369ecdc](https://github.com/trevor-nichols/agentrules-architect/commit/369ecdc4a43b4b3ea3eb0d0825594d57430faca8))
* **claude-code:** modernize model selection and gating ([5806034](https://github.com/trevor-nichols/agentrules-architect/commit/5806034f083b07becaf4298e46090b147d236198))
* **codex:** preserve runtime efforts and refresh Gemini lifecycle ([9c7fae6](https://github.com/trevor-nichols/agentrules-architect/commit/9c7fae69d3a77fd5be9a59763ae4dfeb49a82ee1))
* **deepseek:** migrate provider presets to V4 ([ea4cdc7](https://github.com/trevor-nichols/agentrules-architect/commit/ea4cdc71dc7fa9c078bfdc4f243b015929c7cca4))
* **openai:** add GPT-5.6 model family ([c58d036](https://github.com/trevor-nichols/agentrules-architect/commit/c58d0361160e2ef7207884eb1b21e0fcff7c004c))
* **providers:** refresh 2026 model catalogs and runtimes ([1342cea](https://github.com/trevor-nichols/agentrules-architect/commit/1342cea8b7e5560f18aa2c3e9c30c912dc053a19))
* **xai:** add Grok 4.5 and compatible 4.20 models ([80bf441](https://github.com/trevor-nichols/agentrules-architect/commit/80bf441b5ef3f8ab729b294bb1bbbeb696a7dc2d))


### Bug Fixes

* **anthropic:** stream extended-effort responses ([ad0be67](https://github.com/trevor-nichols/agentrules-architect/commit/ad0be67d3c6f153cdb0101c43ff7310894adbca2))
* **claude-code:** keep alias context runtime-owned ([fe1fc2b](https://github.com/trevor-nichols/agentrules-architect/commit/fe1fc2ba9ff91d8fe176d32c80a65e9d9d3d8aa4))
* **providers:** enforce runtime reasoning contracts ([35bed5e](https://github.com/trevor-nichols/agentrules-architect/commit/35bed5e23545ebc240207364ec682bcc50ae0915))
* **providers:** honor model-specific request contracts ([d364f1a](https://github.com/trevor-nichols/agentrules-architect/commit/d364f1a4aa1ad8054480d82f59f898378efbeb0d))
* **providers:** secure streams and runtime probes ([bcaf330](https://github.com/trevor-nichols/agentrules-architect/commit/bcaf33014b8c48ca92e576ec2d3451c75db6c86a))


### Documentation

* **execplan:** archive provider model refresh ([15d52c9](https://github.com/trevor-nichols/agentrules-architect/commit/15d52c98ed4bf6d6d274352c059980152a14b74f))
* **providers:** scope Anthropic refusal guidance ([481c3d0](https://github.com/trevor-nichols/agentrules-architect/commit/481c3d045cc1b5123de46779fd93e37baf75976c))


### Miscellaneous Chores

* **release:** target 4.2.1 patch release ([a70516c](https://github.com/trevor-nichols/agentrules-architect/commit/a70516c5ef0b39bdc078f4cc06863a06f9aeac58))

## [4.2.0](https://github.com/trevor-nichols/agentrules-architect/compare/v4.1.0...v4.2.0) (2026-06-03)


### Features

* **models:** add current provider model presets ([9a5da4a](https://github.com/trevor-nichols/agentrules-architect/commit/9a5da4a11f465c34ed51aad9c019ca698eeec558))


### Bug Fixes

* **models:** add Gemini 3.5 and remap retired presets ([3726b03](https://github.com/trevor-nichols/agentrules-architect/commit/3726b0329d6ebb80fb3c935114f10dd1caacfb4e))
* **models:** harden codex and claude runtime selection ([c6d42cb](https://github.com/trevor-nichols/agentrules-architect/commit/c6d42cb56ce52e76e940a5ccb6cbe1b603bb32bf))
* **xai:** migrate Grok presets to canonical models ([6ba5c56](https://github.com/trevor-nichols/agentrules-architect/commit/6ba5c5673e520933c8c184ce861283ec66baa2c1))


### Documentation

* **readme:** refresh project overview ([309f2e7](https://github.com/trevor-nichols/agentrules-architect/commit/309f2e7539daf27936d4746c363e21deaf1c02ec))

## [4.1.0](https://github.com/trevor-nichols/agentrules-architect/compare/v4.0.0...v4.1.0) (2026-05-08)


### Features

* **agents:** add Claude Code SDK adapter ([5d1cf06](https://github.com/trevor-nichols/agentrules-architect/commit/5d1cf06e45f808043020ed59c563303c385a2ca7))
* **claude-code:** add Claude Agent SDK runtime integration ([9558f06](https://github.com/trevor-nichols/agentrules-architect/commit/9558f064ea3248a90abb48e9901f679456e0243e))
* **claude-code:** add runtime execution guardrails ([2543d4b](https://github.com/trevor-nichols/agentrules-architect/commit/2543d4bc527fb093abbe2f19d80f2f9e4280d714))
* **cli:** add Claude Code runtime settings ([dd24f18](https://github.com/trevor-nichols/agentrules-architect/commit/dd24f184a6c4bc744697b84fcaa31348d54e7307))
* **config:** add Claude Code runtime foundation ([0299fbb](https://github.com/trevor-nichols/agentrules-architect/commit/0299fbb87f1bbba2e7314cb2dfc17a6d90d3fae9))
* **models:** wire Claude Code runtime presets ([efecbcf](https://github.com/trevor-nichols/agentrules-architect/commit/efecbcf150c46cbff5e6b2ccb2c5f3ff4d20177d))


### Bug Fixes

* **analysis:** fail fast on final generation errors ([64c862c](https://github.com/trevor-nichols/agentrules-architect/commit/64c862c3255cd18e42fa67e03c6af120c7b5e2d3))
* **claude-code:** defer default CLI resolution to SDK ([27e87fe](https://github.com/trevor-nichols/agentrules-architect/commit/27e87feb7ef18e620bb3b94fd7d9879c500e55ad))
* **claude-code:** enforce streaming query timeouts ([3015191](https://github.com/trevor-nichols/agentrules-architect/commit/301519114082c456d8dda039c6424d6d7f05fd08))
* **claude-code:** keep token preflight local ([bb44987](https://github.com/trevor-nichols/agentrules-architect/commit/bb449870d7649b1922ca1f9d0f0f1b2964a7ad67))
* **claude-code:** resolve configured cli path ([b6dd91f](https://github.com/trevor-nichols/agentrules-architect/commit/b6dd91f03901033c59fa3d364b7a61e27f559f52))
* **claude-code:** scrub inherited API key env ([0841e06](https://github.com/trevor-nichols/agentrules-architect/commit/0841e067624ba6556d7be36b7985b3d1ae6fe844))
* **claude-code:** validate sdk default runtime ([7f9deca](https://github.com/trevor-nichols/agentrules-architect/commit/7f9deca23e92d7f901e0bf9180b6258faa68af73))


### Documentation

* **claude-code:** document runtime rollout ([44cf0d3](https://github.com/trevor-nichols/agentrules-architect/commit/44cf0d321bbeb6786ad72875334f3f5d3951f7cb))

## [4.0.0](https://github.com/trevor-nichols/agentrules-architect/compare/v3.8.0...v4.0.0) (2026-05-05)


### ⚠ BREAKING CHANGES

* **execplan:** deprecate archive in favor of complete

### Features

* **execplan:** deprecate archive in favor of complete ([8148fb0](https://github.com/trevor-nichols/agentrules-architect/commit/8148fb0de1dd49d6636fa3e882982d12f5429471))

## [3.8.0](https://github.com/trevor-nichols/agentrules-architect/compare/v3.7.0...v3.8.0) (2026-04-25)


### Features

* **models:** add GPT-5.5 presets and defaults ([72b7131](https://github.com/trevor-nichols/agentrules-architect/commit/72b71312d5ac3fd32858b2bac116fd7df968de52))
* **models:** add GPT-5.5 presets and defaults ([1ecf656](https://github.com/trevor-nichols/agentrules-architect/commit/1ecf65695d165c820e29f7034cc9cdc1de390a8c))

## [3.7.0](https://github.com/trevor-nichols/agentrules-architect/compare/v3.6.0...v3.7.0) (2026-04-05)


### Features

* **execplan:** make complete the canonical history layout ([abd52a8](https://github.com/trevor-nichols/agentrules-architect/commit/abd52a8862932b95f7e50068f34110da96e8d2ce))


### Bug Fixes

* **codex:** harden large phase transport handling ([bb17497](https://github.com/trevor-nichols/agentrules-architect/commit/bb174974c776c5888cc792f451b1227080236d81))
* **execplan:** allow read-only plan locks ([290fd67](https://github.com/trevor-nichols/agentrules-architect/commit/290fd673ff28617dd488ac0f1eb7bc93b84296e0))
* **execplan:** serialize milestone sequence allocation ([66e4d88](https://github.com/trevor-nichols/agentrules-architect/commit/66e4d88f02106a9739b7200263c07d6fcddf45a9))
* **snapshot:** simplify max-depth tree marker ([1c4f7d1](https://github.com/trevor-nichols/agentrules-architect/commit/1c4f7d19d6d0f369f99bcb80d1f04581cd482d7d))

## [3.6.0](https://github.com/trevor-nichols/agentrules-architect/compare/v3.5.0...v3.6.0) (2026-03-21)


### Features

* **openai:** add GPT-5.4 mini and nano presets ([269696a](https://github.com/trevor-nichols/agentrules-architect/commit/269696a324b7c9967ccb867ac2ee1a84fd98ee22))
* **openai:** add GPT-5.4 mini and nano presets ([e5a435d](https://github.com/trevor-nichols/agentrules-architect/commit/e5a435d52a2d4d0cf7d0d6d1284b86dd69c2f9b0))

## [3.4.3](https://github.com/trevor-nichols/agentrules-architect/compare/v3.4.2...v3.4.3) (2026-03-11)


### Bug Fixes

* **ci:** align release-please with vX.Y.Z tag history ([f2d48d6](https://github.com/trevor-nichols/agentrules-architect/commit/f2d48d690a12494080af4c623d438d1cf5f49762))
