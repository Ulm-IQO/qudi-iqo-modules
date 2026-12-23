# `pulsed_data` — typed containers for the pulsed toolchain

The [`pulsed_data`](../src/qudi/logic/pulsed/pulsed_data) package holds the dataclasses that the
pulsed logic modules use for their settings, their measurement data and the information attached to
pulse objects. Before it existed, `PulsedMeasurementLogic` kept its settings in about 20 separate
`StatusVar`s and loose dicts: a typo in a settings key was silently accepted, and a missing key in a
saved file could reset every setting.

**Adding a sequence to the Predefined Methods tab?** You don't need the dataclass details — skip to
[Writing a predefined generate method](#writing-a-predefined-generate-method).

The folder has no `__init__.py` (like the rest of `qudi/logic/`), so import by full module path:

```python
from qudi.logic.pulsed.pulsed_data.pulsed_measurement_logic_data import MicrowaveSettings
```

## Files

| File | Holds |
|---|---|
| [`pulsed_measurement_logic_data.py`](../src/qudi/logic/pulsed/pulsed_data/pulsed_measurement_logic_data.py) | `PulsedMeasurementLogic` settings and data, the info containers attached to pulse objects, `to_plain_metadata()` |
| [`sequence_generator_logic_data.py`](../src/qudi/logic/pulsed/pulsed_data/sequence_generator_logic_data.py) | `SequenceGeneratorLogic` settings, the pulser hardware mirror, sampling and analysis results |
| [`pulsed_measurement.py`](../src/qudi/logic/pulsed/pulsed_data/pulsed_measurement.py) | `PulsedMeasurement`, the container for one measurement's data and metadata |
| [`settings_coercion.py`](../src/qudi/logic/pulsed/pulsed_data/settings_coercion.py) | the helpers every settings setter uses to accept dicts, keywords or dataclasses |

## Conventions

### 1. Settings classes are frozen

```python
from dataclasses import replace
new_settings = replace(old_settings, power=-20.0)   # old_settings is unchanged
```

`settings.power = -20` raises; a change always builds a new object. A settings object pickled into
a saved `.ensemble`/`.sequence` file or handed to another module can therefore not change
afterwards. The freezing is shallow: a dict or set *inside* a frozen object can still be mutated, so
don't.

From a script or notebook, change settings through the logic module's setters rather than
`replace()`. They accept keyword arguments, a plain dict or the dataclass itself, and always store a
new object:

```python
pulsedmeasurementlogic.set_microwave_settings(power=-20.0)
pulsedmeasurementlogic.set_microwave_settings({'power': -20.0})
pulsedmeasurementlogic.set_microwave_settings(new_settings)
```

### 2. Persisted classes implement the same three methods

| Method | Returns | Missing keys |
|---|---|---|
| `to_dict()` | a plain dict | — |
| `from_dict(data)` (classmethod) | a new object | fall back to the **field default** |
| `update_from_dict(data)` | a new object based on `self` | **keep the current value** |

`from_dict` is for rebuilding from a file, `update_from_dict` for a live edit of a few values.

### 3. `from_dict()` tolerates missing and unknown keys

An older status file doesn't contain a field added later. If `from_dict` did `data['new_field']`,
the `KeyError` would make the `StatusVar` constructor fall back to the default object and every
setting in the file would revert. So use `data.get('name', default)`, never `data['name']`, and
ignore unknown keys. `PulsedMeasurementSettings.from_dict()` and `SequenceGeneratorSettings.from_dict()`
also fall back per section, to the module-level `_DEFAULT_*` instances.

### 4. Some classes are mutable on purpose

| Class | Why |
|---|---|
| `AnalysisParameters`, `ExtractionParameters`, `AlternativeSignalSettings` | `PulseAnalyzer` / `PulseExtractor` / `AltPlotAnalyzer` hold this exact object and change it in place |
| `PulsedMeasurementData` | the analysis loop writes into its arrays on every tick |
| `SamplingInformation`, `MeasurementInformation`, `GenerationMethodParameters` | attached to a pulse object and filled in by the generate/sample steps |
| `PulsedMeasurement`, `PulsedMetadata`, `PulseObjects`, `FitResults` | containers whose contents change during a measurement |

For the three shared objects in the first row, `PulsedMeasurementSettings.update_from_dict()` calls
`.update(...)` in place instead of replacing them. Replacing one would leave `PulseAnalyzer` etc.
using the old object.

### 5. Some classes subclass `dict`

`AnalysisParameters`, `ExtractionParameters` and `GenerationMethodParameters` subclass `dict`,
because their keys depend on the selected method and existing code indexes them directly. For these
`isinstance(x, dict)` is `True`, so code that branches on "dict or settings object" must check the
specific class first, as `coerce_settings()` does.

## What holds what

`PulsedMeasurementLogic` keeps one measurement as a `PulsedMeasurement`:

```
PulsedMeasurement                                    [mutable]
├── data : PulsedMeasurementData | None              [mutable]  raw/laser/signal arrays
└── metadata : PulsedMetadata                        [mutable]
    ├── settings : Settings                          [frozen]
    │   ├── measurement_settings : PulsedMeasurementSettings      [frozen]
    │   │   ├── microwave_settings        : MicrowaveSettings     [frozen]
    │   │   ├── fast_counter_settings     : FastCounterSettings   [frozen]
    │   │   ├── readout_settings          : ReadoutSettings       [frozen]
    │   │   ├── alternate_signal_settings : AlternativeSignalSettings  (mutable, shared)
    │   │   ├── extraction_parameters     : ExtractionParameters       (dict subclass, shared)
    │   │   └── analysis_parameters       : AnalysisParameters         (dict subclass, shared)
    │   └── generator_settings : SequenceGeneratorSettings | None      filled in when saving
    ├── objects : PulseObjects                       [mutable]
    │   ├── loaded_asset : PulseBlockEnsemble | PulseSequence | None
    │   ├── ensembles    : {name: PulseBlockEnsemble}   copies, resolved when saving
    │   └── blocks       : {name: PulseBlock}           copies, resolved when saving
    └── fit_results : FitResults                     [mutable]
        ├── primary     : lmfit ModelResult | None
        └── alternative : lmfit ModelResult | None
```

`SequenceGeneratorLogic` keeps its settings as `_generator_settings`:

```
SequenceGeneratorSettings                            [frozen]
├── generation_parameters    : dict
└── pulse_generator_settings : PulseGeneratorSettings           [frozen]
    ├── activation_config : ActivationConfig                    [frozen]
    ├── analog_levels     : AnalogLevels                        [frozen]
    ├── digital_levels    : DigitalLevels                       [frozen]
    └── sample_rate / interleave / flags / upload_speed
```

Every `PulseBlockEnsemble` / `PulseSequence` carries three more containers as attributes:

```
├── .sampling_information         : SamplingInformation         [mutable, dict-like]
├── .measurement_information      : MeasurementInformation      [mutable, dict-like]
└── .generation_method_parameters : GenerationMethodParameters  (dict subclass)
```

Runtime state — `PulsedMasterLogic.status_dict`, the pulser benchmarks, the pause and stash
bookkeeping — is plain attributes and dicts, as before this package.

## Class notes

Only what the docstrings don't make obvious.

**`ActivationConfig`, `AnalogLevels`, `DigitalLevels`** wrap what used to be anonymous tuples.
`as_tuple` / `from_tuple()` convert at the `PulserInterface` boundary, which still uses tuples.

**`PulseGeneratorSettings`** is a local copy of the pulser state, because reading it from hardware
is slow. It is read again from hardware on every activation, so it is not migrated from old status
files.

**`ReadoutSettings`** copies `controlled_variable` and makes it read-only in `__post_init__`. Because
it has a numpy array field, the generated `__eq__` raises *"truth value of an array is ambiguous"*
— comparing two `ReadoutSettings` (or `PulsedMeasurementSettings`) objects with `==` does not work.
`MeasurementInformation` has a custom `__eq__` for the same reason.

**`MeasurementInformation`** describes what a generate method built and feeds `ReadoutSettings` when
*invoke settings* is on. It supports `['key']` access like the old dict, but an unknown key raises
`KeyError` instead of being stored. `is_valid` / `bool()` check the five fields in
`_MANDATORY_FIELDS`.

**`SamplingInformation`** records how a pulse object was sampled.
- `bool(info)` is `bool(info.waveforms)`: `if ensemble.sampling_information:` means "has been
  sampled".
- `pulse_generator_settings` is a plain dict, because the sampling cache compares it with `==` and
  the extraction methods index it.
- Unknown keys are kept in `_legacy_data`, so old files lose nothing — but a typo'd key is also
  accepted silently.
- `generation_parameters` is in `_REJECTED_KEYS`: it is dropped on assignment, in `from_dict()`, and
  from old pickled assets on load. The signal file's `generation parameters` header comes from the
  current settings at save time instead.

**`AssetInfo`, `EnsembleAnalysisResult`, `SequenceAnalysisResult`** are frozen return values of the
sequence generator's analysis methods. Every field of an analysis result is copied into
`SamplingInformation` and pickled with the asset, so a new field there is not private.

**`PulseObjects.to_dict()`** always writes the keys `sequence`, `ensembles` and `blocks`. A loaded
sequence goes in `sequence`; a loaded ensemble goes in `ensembles` and `sequence` stays empty. So
`if not data['sequence']` means "no sequence was loaded". Test the whole value, not its
`ensemble_list`: an empty `PulseSequence` is still a sequence.

**`is_sequence`** is a class attribute on `PulseBlockEnsemble` (`False`) and `PulseSequence`
(`True`), so every saved asset has it without migration. Where an object might not be a pulse asset
at all, use `getattr(asset, 'is_sequence', None)`.

**`FitResults`** holds the lmfit results. They are written to the signal file header as model name
and parameter values, but there is no way to load them back.

## Persistence

| `StatusVar` | Module | Stores |
|---|---|---|
| `_pulsed_measurement` (saved as `_settings`) | `PulsedMeasurementLogic` | only `metadata.settings.measurement_settings` |
| `timer_interval_s`, `fit_configs` | `PulsedMeasurementLogic` | as before |
| `_generator_settings` | `SequenceGeneratorLogic` | `SequenceGeneratorSettings.to_dict()` |
| `_benchmark_write_state`, `_benchmark_load_state` | `SequenceGeneratorLogic` | as before |

**Old status files** are converted once. `_migrate_legacy_settings_if_needed()` in each logic module
checks the raw file against the class's `LEGACY_STATUS_VAR_KEYS`; if it matches the old format, it
writes a `<file>.legacy_backup` copy and rebuilds the settings with `from_legacy_dict()`.

**Old `.ensemble` / `.sequence` files** store the info containers as plain dicts.
`SequenceGeneratorLogic._migrate_legacy_info_containers()` converts them when the asset is loaded.

## Changing settings

```
GUI widget changed
 └─► PulsedMasterLogic.set_..._settings(dict)
      └─► as_settings_dict()            → a plain dict (a Qt signal can't carry a dataclass)
           └─► queued signal → owning logic module's setter
                └─► coerce_settings()   → a new settings object, stored
                     └─► ...Updated signal → GUI redraws
```

- `coerce_settings(value, kwargs, current, cls)`: an instance of `cls` replaces the settings
  completely; a dict or keywords update only the keys given (`current.update_from_dict`).
- `as_settings_dict(value, kwargs, cls=None)`: turns the same inputs into a fresh plain dict.
- Bad input raises `SettingsTypeError` (a `TypeError` subclass). Queued slots log it, re-emit the
  unchanged settings so the GUI snaps back, and return, since an exception in a queued slot has no
  caller. Any other `TypeError` is a programming error and is not caught.

**Generation parameters are a plain dict.** `set_generation_parameters()` merges the given keys into
the current dict. A `laser_channel`, `sync_channel`, `gate_channel` or `microwave_channel` naming an
inactive channel is rejected with an error. An unknown key logs a warning and is added, then saved
in the status file like any other. So a lab-specific global parameter needs no code change:

```python
sequencegeneratorlogic.set_generation_parameters(green_aom_delay=700e-9)
self.generation_parameters['green_aom_delay']      # inside a generate method
```

## Saved `.dat` headers

Each raw, laser and signal file header contains, besides the long-standing flat keys:

- `pulsed measurement settings` — `Settings.to_metadata_dict()`
- `loaded asset name`
- `pulse objects` — `PulseObjects.to_metadata_dict()`: the loaded asset plus every ensemble and
  block it references, without per-sample arrays

A container that a file already writes flat at its top level (e.g. `fast counter settings`) is left
out of the nested block, so it appears only once per file. Which ones each file omits is set by
`_RAW_METADATA_OMIT` / `_LASER_METADATA_OMIT` / `_SIGNAL_METADATA_OMIT` in
`pulsed_measurement_logic.py`.

All metadata passes through `to_plain_metadata()` before saving. `qudi.util.datastorage` writes
values with `repr()` and reads them back with `eval()`, and some reprs can't be evaluated: numpy
arrays (`array([...])`, also shortened with `...` above 1000 elements), numpy scalars
(`np.int64(5)`), enums, and `nan`/`inf`. A value that fails to parse comes back as a `str` without
any error. `to_plain_metadata()` therefore converts arrays to lists, numpy scalars and enums to plain
values, sets to sorted lists, and objects with `to_dict()` through it. Non-finite floats become the
strings `'nan'`, `'inf'`, `'-inf'` — read them back with `float(v)`. This matters in practice:
`upload_speed` is NaN until the pulser has been benchmarked.

The signal file always contains the error columns, with one header per column (also for alternating
data); `with_error` only controls the error bars in the thumbnail.

## Writing a predefined generate method

Generate methods live in
[`predefined_generate_methods/`](../src/qudi/logic/pulsed/predefined_generate_methods). Most
mistakes fail silently, so check the symptom table below if something doesn't show up.

**Discovery.** A method appears on the tab if it is a method of a class inheriting
`PredefinedGeneratorBase`, its name starts with `generate_`, and its module is in
`qudi.logic.pulsed.predefined_generate_methods` or a path in the `additional_predefined_methods_path`
ConfigOption of `SequenceGeneratorLogic`, and imports without error. `generate_rabi` is shown as
**rabi**.

**Contract.**
- Return three lists: `created_blocks, created_ensembles, created_sequences` (any may be empty).
- A `name` argument is mandatory; without it generation fails with an error.
- Arguments not in the signature are dropped, logged only at `debug` level.
- Every argument needs a default of type `bool`, `float`, `int`, `str` or `Enum` to get a widget.
  Float names containing `amp`/`volt` get a `V` suffix, `freq` gets `Hz`, and `tau`/`period`/`time`
  get `s`.

**Global parameters.** Values shared by several methods belong in the generation parameters (see
[Changing settings](#changing-settings)). The helper properties on `PredefinedGeneratorBase`
(`self.laser_length`, `self.microwave_amplitude`, ...) read the built-in ones. In the tab's global
grid, a parameter ending in `_channel` becomes a drop-down of the active channels, and
`laser_channel`/`sync_channel`/`gate_channel` are on the Pulse Editor tab instead.

**Invoke settings.** Fill in the five mandatory `measurement_information` fields, or invoke settings
silently does nothing:

```python
import numpy as np
from qudi.logic.pulsed.pulse_objects import PulseBlock, PulseBlockEnsemble, PredefinedGeneratorBase


class MyLabGenerator(PredefinedGeneratorBase):

    def generate_my_sequence(self, name='my_seq', tau_start=10.0e-9, tau_step=10.0e-9,
                             num_of_points=50):
        created_blocks, created_ensembles, created_sequences = list(), list(), list()
        tau_array = tau_start + np.arange(num_of_points) * tau_step

        block = PulseBlock(name=name)
        block.append(self._get_mw_element(length=tau_start, increment=tau_step,
                                          amp=self.microwave_amplitude,
                                          freq=self.microwave_frequency, phase=0))
        block.append(self._get_laser_gate_element(length=self.laser_length, increment=0))
        block.append(self._get_delay_gate_element())
        block.append(self._get_idle_element(length=self.wait_time, increment=0))
        created_blocks.append(block)

        ensemble = PulseBlockEnsemble(name=name, rotating_frame=False)
        ensemble.append((block.name, num_of_points - 1))
        self._add_trigger(created_blocks=created_blocks, block_ensemble=ensemble)

        info = ensemble.measurement_information
        info.number_of_lasers = num_of_points            # mandatory
        info.controlled_variable = tau_array             # mandatory
        info.laser_ignore_list = list()                  # mandatory
        info.alternating = False                         # mandatory
        info.counting_length = self._get_ensemble_count_length(
            ensemble=ensemble, created_blocks=created_blocks)  # mandatory
        info.units = ('s', '')                           # optional, axis units
        info.labels = ('Tau', 'Signal')                  # optional, axis labels

        created_ensembles.append(ensemble)
        return created_blocks, created_ensembles, created_sequences
```

`generate_rabi` in
[`basic_predefined_methods.py`](../src/qudi/logic/pulsed/predefined_generate_methods/basic_predefined_methods.py)
is the shortest complete example.

| Symptom | Cause |
|---|---|
| Method missing from the tab | class doesn't inherit `PredefinedGeneratorBase`, name lacks `generate_`, module outside both search paths, or an import error |
| A parameter has no input box | no default, or its type isn't `bool`/`float`/`int`/`str`/`Enum` (error in the log) |
| A passed parameter is ignored | not in the signature — check the spelling |
| Invoke settings does nothing | a mandatory `measurement_information` field is missing |
| An ensemble-only method produces a sequence | the pulser requires sequences (`SequenceOption.FORCED`), so a default `PulseSequence` of the same name is added |
| A changed generation parameter has no effect | parameters are read when the method runs; regenerate and re-sample |

## Adding a field to a settings dataclass

1. Declare it with a type and a default.
2. Add it to `to_dict()`, copying mutable values.
3. Read it in `from_dict()` with `data.get('name', default)`.
4. Read it in `update_from_dict()` with `data.get('name', self.name)`.
5. Update the module's `_DEFAULT_*` instance if there is one.
6. Add a widget in `pulsed_maingui.py` if users should set it.
7. Add it to the round-trip test.

For a numpy array field, check whether anything compares instances (see `ReadoutSettings`). For the
shared mutable classes, `update_from_dict()` must change and return `self`.

## Pitfalls

- `replace(settings, power=-20)` returns a new object; on its own it changes nothing.
- `if x.sampling_information:` means "has been sampled", not "is not None". `MeasurementInformation`
  is falsy until all mandatory fields are set.
- Replacing a shared mutable object (e.g. `analysis_parameters`) instead of updating it disconnects
  the analyzer from it.
- `.copy()` differs per class — check it before assuming a copy is independent.
- A typo'd key on `SamplingInformation` lands in `_legacy_data` without an error.
- If settings reset unexpectedly, look for a traceback in the qudi log: a `from_dict()` that raises
  makes the `StatusVar` fall back to the default object.

## Tests

[`tests/test_pulsed_measurement.py`](../tests/test_pulsed_measurement.py) covers the `to_dict()` /
`from_dict()` round trips, missing-key tolerance, both `from_legacy_dict()` paths, closure
resolution and the saved file headers.

```
python -m pytest tests/test_pulsed_measurement.py
```
