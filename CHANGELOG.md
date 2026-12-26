# CHANGELOG

<!-- version list -->

## v1.0.0 (2026-12-26)

### 📦 Build System

- Bump filelock from 4.2.4 to 4.3.0 ([#128](https://github.com/adriamontoto/clock-pattern/pull/128),
  [`a78eaee`](https://github.com/adriamontoto/clock-pattern/commit/a78eaeefd9aeed4f7bcff20d610cd6e3ca6fa42c))

- Bump the uv-minor-patch group across 1 directory with 7 updates
  ([#126](https://github.com/adriamontoto/clock-pattern/pull/126),
  [`43e2065`](https://github.com/adriamontoto/clock-pattern/commit/43e20651d8c4adac829f923292cabf7ed3be3a50))

- Expand package description and keywords
  ([`cf1a704`](https://github.com/adriamontoto/clock-pattern/commit/cf1a704311e3c0ac699f3b05c28eec3cfcb6464c))

- Update ty to 0.0.115 and rename its rules
  ([`878c31e`](https://github.com/adriamontoto/clock-pattern/commit/878c31e49351c0a9aa759c068342d0f38b3a8b9d))

### 🤖 Continuous Integration

- Bump https://github.com/commitizen-tools/commitizen from v4.18.0 to 4.19.4
  ([#127](https://github.com/adriamontoto/clock-pattern/pull/127),
  [`fab2f1b`](https://github.com/adriamontoto/clock-pattern/commit/fab2f1bc8d584ceb44f3e79acf49c0807620930c))

- Bump https://github.com/commitizen-tools/commitizen from v4.19.4 to 4.20.1
  ([#130](https://github.com/adriamontoto/clock-pattern/pull/130),
  [`77723bf`](https://github.com/adriamontoto/clock-pattern/commit/77723bf61dbf96f3bacfdc16e22ac4d7ae2f8c87))

- Bump the actions-minor-patch group across 1 directory with 10 updates
  ([#120](https://github.com/adriamontoto/clock-pattern/pull/120),
  [`40e3c46`](https://github.com/adriamontoto/clock-pattern/commit/40e3c46be1d5205e4843c88b677fc951e485a1e5))

- Bump the actions-minor-patch group across 1 directory with 5 updates
  ([#129](https://github.com/adriamontoto/clock-pattern/pull/129),
  [`04e0e59`](https://github.com/adriamontoto/clock-pattern/commit/04e0e59fccd07be7699794f30e40b03cb32f02fb))

- Bump the actions-minor-patch group with 2 updates
  ([#133](https://github.com/adriamontoto/clock-pattern/pull/133),
  [`6fa6937`](https://github.com/adriamontoto/clock-pattern/commit/6fa69371339fa75cc71b7961995202bdf80659b9))

- Commits do not trigger a release by themselves
  ([`d1e92b7`](https://github.com/adriamontoto/clock-pattern/commit/d1e92b7cbf2cbee5342bdf030522752a12cdd703))

### 📚 Documentation

- Align guides and agent skill with the current API
  ([`09c9bb9`](https://github.com/adriamontoto/clock-pattern/commit/09c9bb91329943d979fea5170244ecf2f34d71d8))

### ✨ Features

- **clocks**: Implement return value sequences and strict mode to MockClock
  ([`bc3843f`](https://github.com/adriamontoto/clock-pattern/commit/bc3843f5d89a25d6daaeccca0585977d15731bec))

- **deadlines**: Implement async deadlines, restart and nested contexts
  ([`6bef7cf`](https://github.com/adriamontoto/clock-pattern/commit/6bef7cfa08bde93791daad2df14d2e6c1cdd3010))

- **retriers**: Implement on_retry hook and deadline, and validate retry_on
  ([`9e875b5`](https://github.com/adriamontoto/clock-pattern/commit/9e875b58ed7823587cbf43bf0d5afe38da44ed81))

- **stopwatches**: Make Stopwatch a contract and add SystemStopwatch and MockStopwatch
  ([`6b5f24b`](https://github.com/adriamontoto/clock-pattern/commit/6b5f24b73465808b14b30b2a4a27904193ccd401))

### 🔨 Refactoring

- **pollers**: Share validation and timeout rules in PollPolicy
  ([`bf67570`](https://github.com/adriamontoto/clock-pattern/commit/bf67570bac33865fc00758c60bd71cb4053950b6))

### 🧪 Testing

- Remove docstrings from tests
  ([`f15bae9`](https://github.com/adriamontoto/clock-pattern/commit/f15bae9056b796c445fb8799f8f2647ecdea341c))

- **clocks**: Exclude tzinfo from invalid timezone types
  ([`ed4e9fd`](https://github.com/adriamontoto/clock-pattern/commit/ed4e9fd9b81db8de19aabbefc0ce067688a71d81))

## v0.13.0 (2026-11-07)

### ✨ Features

- Remove python-dateutil dependency
  ([`0d9ad0b`](https://github.com/adriamontoto/clock-pattern/commit/0d9ad0b5e6d319f4e3258942c440f0d8f4a9bf4d))

## v0.12.0 (2026-11-06)

### 📦 Build System

- Add configuration for uv tool decencies management
  ([`7b006a8`](https://github.com/adriamontoto/clock-pattern/commit/7b006a8966d0be46262f8ade84f9e2465c1e69cd))

- Harden uv execution
  ([`8447395`](https://github.com/adriamontoto/clock-pattern/commit/8447395196a373830504c5ffe0c5d390a76e7059))

### 🤖 Continuous Integration

- Bump the actions-minor-patch group with 2 updates
  ([#101](https://github.com/adriamontoto/clock-pattern/pull/101),
  [`b357ee4`](https://github.com/adriamontoto/clock-pattern/commit/b357ee4786dbfd00cda4c92d8b3ed1f947d9c69b))

### 📚 Documentation

- **ci**: Correct generated changelog release spacing
  ([`3c6c157`](https://github.com/adriamontoto/clock-pattern/commit/3c6c157807ffd863bc5d5375ffe6bc4028439f19))

### ✨ Features

- Bump to python3.15
  ([`176d62e`](https://github.com/adriamontoto/clock-pattern/commit/176d62efe872b8afcae975c321f25295ad1d60be))

## v0.11.0 (2026-09-08)

### 📦 Build System

- Install typing-extensions when python is < 3.12
  ([`d60404c`](https://github.com/adriamontoto/clock-pattern/commit/d60404c5056d774b448d1278cb5fd7f8cbbf913c))

### 🧹 Chores

- Update semantic releases configuration
  ([`471ac3a`](https://github.com/adriamontoto/clock-pattern/commit/471ac3a02f01b0f67db2490402d8f66a51c176d8))

### 🤖 Continuous Integration

- Bump https://github.com/commitizen-tools/commitizen from v4.7.1 to 4.18.0
  ([#97](https://github.com/adriamontoto/clock-pattern/pull/97),
  [`33c0241`](https://github.com/adriamontoto/clock-pattern/commit/33c0241740db4f9e21d88f8cdbf51b770abecd7f))

- Bump https://github.com/gitleaks/gitleaks from v8.27.0 to 8.30.1
  ([#98](https://github.com/adriamontoto/clock-pattern/pull/98),
  [`ce15619`](https://github.com/adriamontoto/clock-pattern/commit/ce156196d950fb3eca4e32d4e2fa221df4a4eb80))

- Bump https://github.com/pre-commit/pre-commit-hooks from v5.0.0 to 6.0.0
  ([#96](https://github.com/adriamontoto/clock-pattern/pull/96),
  [`5b10e9a`](https://github.com/adriamontoto/clock-pattern/commit/5b10e9a9b03b33b61e9551ffd7abed1d30e86a9b))

- Bump the actions-minor-patch group with 3 updates
  ([#99](https://github.com/adriamontoto/clock-pattern/pull/99),
  [`036531e`](https://github.com/adriamontoto/clock-pattern/commit/036531efd326e88506d1d1cd317405310790145b))

- Fix github actions and precommit have no cooldown per sematic version
  ([`75cd9c6`](https://github.com/adriamontoto/clock-pattern/commit/75cd9c68177342c95f3bc0135f37dc36e75d1af5))

- Update python-semantic-release version and remove click constraint
  ([`716998d`](https://github.com/adriamontoto/clock-pattern/commit/716998d93f3835246abd11fb02263956a3631f7e))

### 📚 Documentation

- Add examples of the repository
  ([`a3b91a3`](https://github.com/adriamontoto/clock-pattern/commit/a3b91a33b5da21de78168aa68889774ab70ca2a9))

- Update deepwiki references
  ([`d210300`](https://github.com/adriamontoto/clock-pattern/commit/d2103009f15cd19671ff2497346c3ed5583fd174))

### ✨ Features

- Enhance timeout handling in pollers with cooperative checks
  ([`d94283b`](https://github.com/adriamontoto/clock-pattern/commit/d94283b3608191795112e3444a1c656653d201e6))

- Implement set and advance methods to fixed clock
  ([`df88206`](https://github.com/adriamontoto/clock-pattern/commit/df882069838eb82aabfffce7c1c39a1e92c69c82))

- Make sleeper do not wait for all time when cancellation error is raised
  ([`a4e96de`](https://github.com/adriamontoto/clock-pattern/commit/a4e96de9264da3a6c9ab1fe37a45ea49678a4bec))

- **pollers**: Enhance SystemPollerAsync with timeout handling and cancellation propagation
  ([`34a2520`](https://github.com/adriamontoto/clock-pattern/commit/34a25209c2881099d30926ae6d271a253ecf9e9d))

- **retriers**: Implement max_delay_seconds parameter to SystemRetrier and SystemRetrierAsync
  ([`c2fd63f`](https://github.com/adriamontoto/clock-pattern/commit/c2fd63f21c28ce6a4f133ed034d5256c7a2e4148))


## v0.10.0 (2026-09-02)

### 📦 Build System

- Add constraint for clock dependency
  ([`311c5e1`](https://github.com/adriamontoto/clock-pattern/commit/311c5e1eac3da9b30154e79b27418e25c525b6a2))

### ✨ Features

- Implement deadlines
  ([`bb9b51b`](https://github.com/adriamontoto/clock-pattern/commit/bb9b51b6358404ab183930a83af408bec3c0f1ac))

- Implement pollers
  ([`2e9ebcb`](https://github.com/adriamontoto/clock-pattern/commit/2e9ebcba1794d201aca10bfa09256a8f65da05c4))

- Implement retriers
  ([`99bb631`](https://github.com/adriamontoto/clock-pattern/commit/99bb6314cd8ae22eb1fc7adc6168cbc2ad85981f))

## v0.9.0 (2026-08-23)

### ✨ Features

- Implement Sleeper and SleeperAsync for sync and async sleeping
  ([`22083c1`](https://github.com/adriamontoto/clock-pattern/commit/22083c1c826c3a2be33787a9c52edf35ee675e2e))

- Implement stopwatch
  ([`572637f`](https://github.com/adriamontoto/clock-pattern/commit/572637f5b3cadfa007309556086409ef9b2f804e))

## v0.8.0 (2026-08-18)

### ✨ Features

- Implement monotonic clock
  ([`2eeb586`](https://github.com/adriamontoto/clock-pattern/commit/2eeb5860768659fbee66095f9417608b6620d281))

## v0.7.0 (2026-05-20)

### ✨ Features

- Introduce AGENTS.md
  ([`f4ad97e`](https://github.com/adriamontoto/clock-pattern/commit/f4ad97e1363f6fb3ccc50e0056d6ecc012861638))

## v0.6.0 (2025-12-10)

### ✨ Features

- Support python 3.14
  ([`85c3c3f`](https://github.com/adriamontoto/clock-pattern/commit/85c3c3f6fd7c69c276e2fb950bef09670f6d00e4))

## v0.5.0 (2025-06-23)

### ✨ Features

- Improve package imports
  ([`30a5c71`](https://github.com/adriamontoto/clock-pattern/commit/30a5c71cfcc15520239c8bd1f1efabc0ce673bb8))

## v0.4.0 (2025-06-21)

### ✨ Features

- Implement mock clock
  ([`0876d5b`](https://github.com/adriamontoto/clock-pattern/commit/0876d5bcead93748ec855d87eec260b8d3677c38))

## v0.3.0 (2025-06-21)

### ✨ Features

- Implement fixed time clock
  ([`d4aab23`](https://github.com/adriamontoto/clock-pattern/commit/d4aab23e6910a22e76064954faeb58f0d13e471b))

## v0.2.0 (2025-06-21)

### ✨ Features

- Implement UTC clock
  ([`f61d1e5`](https://github.com/adriamontoto/clock-pattern/commit/f61d1e57d5fe02a9c48e2882446b14a417ab7cc7))

## v0.1.0 (2025-06-21)

### ✨ Features

- Implement clock interface
  ([`b4b2614`](https://github.com/adriamontoto/clock-pattern/commit/b4b261471a351f1c738944be76ebbf63ee93077b))

- Implement system clock
  ([`1caab11`](https://github.com/adriamontoto/clock-pattern/commit/1caab1195a78f8e302ac66c735d1a607d1479d1d))
