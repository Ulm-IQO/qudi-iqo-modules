# -*- coding: utf-8 -*-
"""
Settings containers for SequenceGeneratorLogic: generation parameters and pulse generator
settings.

Copyright (c) 2021, the qudi developers. See the AUTHORS.md file at the top-level directory of this
distribution and on <https://github.com/Ulm-IQO/qudi-iqo-modules/>

This file is part of qudi.

Qudi is free software: you can redistribute it and/or modify it under the terms of
the GNU Lesser General Public License as published by the Free Software Foundation,
either version 3 of the License, or (at your option) any later version.

Qudi is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY;
without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.
See the GNU Lesser General Public License for more details.

You should have received a copy of the GNU Lesser General Public License along with qudi.
If not, see <https://www.gnu.org/licenses/>.
"""
from dataclasses import dataclass, replace, field, fields
from typing import ClassVar, Optional
import numpy as np

from qudi.logic.pulsed.sampling_functions import PulseEnvelope, PulseEnvelopeType

def _as_bool(value):
    """Convert a value to bool, treating only '1', 'true', 'yes' and 'on' as True for strings."""
    if isinstance(value, str):
        return value.strip().lower() in ('1', 'true', 'yes', 'on')
    return bool(value)


@dataclass(frozen=True)
class ActivationConfig:
    """Name of an activation config and the channels it activates."""

    name: str
    channels: set

    @property
    def as_tuple(self):
        return (self.name, set(self.channels))

    def to_dict(self):
        return {'name': self.name, 'channels': set(self.channels)}

    @classmethod
    def from_dict(cls, data):
        return cls(name=str(data['name']), channels=set(data['channels']))

    @classmethod
    def from_tuple(cls, name, channels):
        return cls(name=str(name), channels=set(channels))

    def update_from_dict(self, data):
        return replace(
            self,
            name=str(data.get('name', self.name)),
            channels=set(data.get('channels', self.channels)),
        )


@dataclass(frozen=True)
class AnalogLevels:
    """Analog channel amplitudes (peak-to-peak) and offsets, keyed by channel."""

    amplitude: dict
    offset: dict

    @property
    def as_tuple(self):
        return (dict(self.amplitude), dict(self.offset))

    def to_dict(self):
        return {'amplitude': dict(self.amplitude), 'offset': dict(self.offset)}

    @classmethod
    def from_dict(cls, data):
        return cls(amplitude=dict(data['amplitude']), offset=dict(data['offset']))

    @classmethod
    def from_tuple(cls, levels):
        amplitude, offset = levels
        return cls(amplitude=dict(amplitude), offset=dict(offset))

    def update_from_dict(self, data):
        return replace(
            self,
            amplitude=dict(data.get('amplitude', self.amplitude)),
            offset=dict(data.get('offset', self.offset)),
        )


@dataclass(frozen=True)
class DigitalLevels:
    """Digital channel low and high voltages, keyed by channel."""

    low: dict
    high: dict

    @property
    def as_tuple(self):
        return (dict(self.low), dict(self.high))

    def to_dict(self):
        return {'low': dict(self.low), 'high': dict(self.high)}

    @classmethod
    def from_dict(cls, data):
        return cls(low=dict(data['low']), high=dict(data['high']))

    @classmethod
    def from_tuple(cls, levels):
        low, high = levels
        return cls(low=dict(low), high=dict(high))

    def update_from_dict(self, data):
        return replace(
            self,
            low=dict(data.get('low', self.low)),
            high=dict(data.get('high', self.high)),
        )


@dataclass(frozen=True)
class PulseGeneratorSettings:
    """Local copy of the pulse generator hardware settings."""

    activation_config: ActivationConfig
    sample_rate: float
    analog_levels: AnalogLevels
    digital_levels: DigitalLevels
    interleave: bool
    flags: set
    upload_speed: float

    @property
    def analog_channels(self):
        return {chnl for chnl in self.activation_config.channels if chnl.startswith('a_ch')}

    @property
    def digital_channels(self):
        return {chnl for chnl in self.activation_config.channels if chnl.startswith('d_ch')}

    def to_dict(self):
        return {
            'activation_config': self.activation_config.as_tuple,
            'sample_rate': float(self.sample_rate),
            'analog_levels': self.analog_levels.as_tuple,
            'digital_levels': self.digital_levels.as_tuple,
            'interleave': bool(self.interleave),
            'flags': set(self.flags),
            'upload_speed': float(self.upload_speed),
        }

    @classmethod
    def from_dict(cls, data):
        return cls(
            activation_config=ActivationConfig.from_tuple(*data['activation_config']),
            sample_rate=float(data['sample_rate']),
            analog_levels=AnalogLevels.from_tuple(data['analog_levels']),
            digital_levels=DigitalLevels.from_tuple(data['digital_levels']),
            interleave=_as_bool(data['interleave']),
            flags=set(data['flags']),
            upload_speed=float(data['upload_speed']),
        )

    def update_from_dict(self, data):
        activation_config = self.activation_config
        if 'activation_config' in data:
            value = data['activation_config']
            activation_config = value if isinstance(value, ActivationConfig) else ActivationConfig.from_tuple(*value)

        analog_levels = self.analog_levels
        if 'analog_levels' in data:
            value = data['analog_levels']
            analog_levels = value if isinstance(value, AnalogLevels) else AnalogLevels.from_tuple(value)

        digital_levels = self.digital_levels
        if 'digital_levels' in data:
            value = data['digital_levels']
            digital_levels = value if isinstance(value, DigitalLevels) else DigitalLevels.from_tuple(value)

        return replace(
            self,
            activation_config=activation_config,
            sample_rate=float(data.get('sample_rate', self.sample_rate)),
            analog_levels=analog_levels,
            digital_levels=digital_levels,
            interleave=_as_bool(data.get('interleave', self.interleave)),
            flags=set(data.get('flags', self.flags)),
            upload_speed=float(data.get('upload_speed', self.upload_speed)),
        )


@dataclass(frozen=True)
class AssetInfo:
    """Length and number of laser pulses of a sampled ensemble or sequence."""

    length_s: float
    length_bins: int
    number_of_lasers: int

    @property
    def as_tuple(self):
        return (self.length_s, self.length_bins, self.number_of_lasers)

    def __iter__(self):
        return iter(self.as_tuple)

    def __len__(self):
        return len(self.as_tuple)

    def __getitem__(self, index):
        return self.as_tuple[index]

    def to_dict(self):
        return {
            'length_s': self.length_s,
            'length_bins': self.length_bins,
            'number_of_lasers': self.number_of_lasers,
        }

    @classmethod
    def from_dict(cls, data):
        return cls(
            length_s=float(data['length_s']),
            length_bins=int(data['length_bins']),
            number_of_lasers=int(data['number_of_lasers']),
        )

    @classmethod
    def from_tuple(cls, values):
        length_s, length_bins, number_of_lasers = values
        return cls(length_s=float(length_s), length_bins=int(length_bins), number_of_lasers=int(number_of_lasers))


@dataclass(frozen=True)
class EnsembleAnalysisResult:
    """Result of SequenceGeneratorLogic.analyze_block_ensemble()."""

    number_of_samples: int
    number_of_elements: int
    elements_length_bins: np.ndarray
    digital_rising_bins: dict
    digital_falling_bins: dict
    analog_channels: set
    digital_channels: set
    channel_set: set
    ideal_length: float
    laser_rising_bins: np.ndarray
    laser_falling_bins: np.ndarray


@dataclass(frozen=True)
class SequenceAnalysisResult:
    """Result of SequenceGeneratorLogic.analyze_sequence(), in total and per step."""

    digital_channels: set
    analog_channels: set
    channel_set: set
    digital_rising_bins: dict
    digital_falling_bins: dict
    number_of_steps: int
    number_of_samples: int
    number_of_samples_per_step: np.ndarray
    number_of_ensembles: int
    ensemble_names: set
    number_of_elements: int
    number_of_elements_per_step: np.ndarray
    elements_length_bins_per_step: list
    ideal_length_per_step: np.ndarray
    ideal_length: float
    laser_rising_bins: np.ndarray
    laser_falling_bins: np.ndarray


@dataclass
class SamplingInformation:
    """Sampling results and waveform names of a sampled ensemble or sequence.

    pulse_generator_settings is kept as a plain dict, since the extraction methods and the
    sampling cache use it as one.
    """
    waveforms: list = field(default_factory=list)
    pulse_generator_settings: Optional[dict] = None
    number_of_samples: int = 0
    number_of_elements: int = 0
    elements_length_bins: np.ndarray = field(default_factory=lambda: np.empty(0, dtype='int64'))
    ideal_length: float = 0.0
    # Used by the ungated extraction methods
    laser_rising_bins: np.ndarray = field(default_factory=lambda: np.empty(0, dtype='int64'))
    laser_falling_bins: np.ndarray = field(default_factory=lambda: np.empty(0, dtype='int64'))

    # Sequence-specific fields
    step_waveform_list: list = field(default_factory=list)
    ensemble_info: dict = field(default_factory=dict)

    # Unknown keys
    _legacy_data: dict = field(default_factory=dict)

    #: Keys that are dropped instead of stored in _legacy_data. Generation parameters belong to
    #: SequenceGeneratorSettings; this also removes them from older saved assets.
    _REJECTED_KEYS: ClassVar[frozenset] = frozenset({'generation_parameters'})

    def __bool__(self):
        """True if the asset has been sampled, i.e. waveforms are stored."""
        return bool(self.waveforms)

    def _field_names(self):
        return {f.name for f in fields(self) if f.name != '_legacy_data'}

    def __contains__(self, key):
        return key in self._field_names() or key in self._legacy_data

    def __getitem__(self, key):
        if key in self._field_names():
            return getattr(self, key)
        if key in self._legacy_data:
            return self._legacy_data[key]
        raise KeyError(key)

    def __setitem__(self, key, value):
        if key in self._REJECTED_KEYS:
            return
        if key in self._field_names():
            setattr(self, key, value)
        else:
            self._legacy_data[key] = value

    def __delitem__(self, key):
        if key in self._field_names():
            raise KeyError('Cannot delete required field "{0}" from SamplingInformation.'.format(key))
        del self._legacy_data[key]

    def get(self, key, default=None):
        try:
            return self[key]
        except KeyError:
            return default

    def update(self, other=(), **kwargs):
        items = other.items() if hasattr(other, 'items') else other
        for key, value in items:
            self[key] = value
        for key, value in kwargs.items():
            self[key] = value

    def copy(self):
        """Return an independent copy."""
        return replace(
            self,
            waveforms=list(self.waveforms),
            pulse_generator_settings=(
                None if self.pulse_generator_settings is None else dict(self.pulse_generator_settings)
            ),
            elements_length_bins=self.elements_length_bins.copy(),
            laser_rising_bins=self.laser_rising_bins.copy(),
            laser_falling_bins=self.laser_falling_bins.copy(),
            step_waveform_list=list(self.step_waveform_list),
            ensemble_info=dict(self.ensemble_info),
            _legacy_data=dict(self._legacy_data),
        )

    def to_dict(self) -> dict:
        """Flat dict of all fields and unknown keys."""
        data = {name: getattr(self, name) for name in self._field_names()}
        data.update(self._legacy_data)
        return data

    @classmethod
    def from_dict(cls, data: dict):
        """Build from a dict. Unknown keys are kept in _legacy_data."""
        if not data:
            return cls()

        # A YAML dump contains '_legacy_data' as a key, so merge it instead of passing it twice
        known_field_names = {f.name for f in fields(cls) if f.name != '_legacy_data'}
        init_kwargs = {}
        legacy_kwargs = {
            key: value
            for key, value in (data.get('_legacy_data') or {}).items()
            if key not in cls._REJECTED_KEYS
        }

        for key, value in data.items():
            if key == '_legacy_data' or key in cls._REJECTED_KEYS:
                continue
            elif key in known_field_names:
                init_kwargs[key] = value
            else:
                legacy_kwargs[key] = value

        return cls(**init_kwargs, _legacy_data=legacy_kwargs)


# Defaults used by SequenceGeneratorSettings.from_dict() for missing keys and by
# SequenceGeneratorLogic for new settings.
def _default_generation_parameters():
    """Default generation parameters, as on main. Returns a new dict on every call."""
    return {
        'laser_channel': 'd_ch1',
        'sync_channel': '',
        'gate_channel': '',
        'microwave_channel': 'a_ch1',
        'microwave_frequency': 2.87e9,
        'microwave_amplitude': 0.0,
        'rabi_period': 100e-9,
        'laser_length': 3e-6,
        'laser_delay': 500e-9,
        'wait_time': 1e-6,
        'analog_trigger_voltage': 0.0,
        'optimal_control_assets_path': 'C:\\Software\\qudi_data\\optimal_control_assets',
        'pulse_envelope': PulseEnvelope(PulseEnvelopeType.rectangle),
        'pulse_envelope_order': 1,
    }


_DEFAULT_PULSE_GENERATOR_SETTINGS = PulseGeneratorSettings(
    activation_config=ActivationConfig(name='', channels=set()),
    sample_rate=0.0,
    analog_levels=AnalogLevels(amplitude=dict(), offset=dict()),
    digital_levels=DigitalLevels(low=dict(), high=dict()),
    interleave=False,
    flags=set(),
    upload_speed=np.nan,
)


@dataclass(frozen=True)
class SequenceGeneratorSettings:
    """Settings saved by SequenceGeneratorLogic: generation parameters and pulse generator
    settings."""

    generation_parameters: dict
    pulse_generator_settings: PulseGeneratorSettings

    def to_dict(self):
        return {
            'generation_parameters': dict(self.generation_parameters),
            'pulse_generator_settings': self.pulse_generator_settings.to_dict(),
        }

    @classmethod
    def from_dict(cls, data):
        """Missing keys fall back to their defaults."""
        saved = data.get('generation_parameters')
        return cls(
            generation_parameters={
                **_default_generation_parameters(),
                **(saved if isinstance(saved, dict) else {}),
            },
            pulse_generator_settings=(
                PulseGeneratorSettings.from_dict(data['pulse_generator_settings'])
                if 'pulse_generator_settings' in data
                else _DEFAULT_PULSE_GENERATOR_SETTINGS
            ),
        )

    #: StatusVar names of the old status file format, used to detect it.
    LEGACY_STATUS_VAR_KEYS = frozenset({'_generation_parameters'})

    @classmethod
    def from_legacy_dict(cls, raw):
        """Build settings from the old status file format.

        pulse_generator_settings is not saved in the old format and is read from hardware on
        activation.
        """
        generation_parameters = raw.get('_generation_parameters')
        return cls(
            generation_parameters={
                **_default_generation_parameters(),
                **(generation_parameters if isinstance(generation_parameters, dict) else {}),
            },
            pulse_generator_settings=_DEFAULT_PULSE_GENERATOR_SETTINGS,
        )

    def update_from_dict(self, data):
        generation_parameters = self.generation_parameters
        if 'generation_parameters' in data:
            generation_parameters = {**self.generation_parameters, **data['generation_parameters']}

        pulse_generator_settings = self.pulse_generator_settings
        if 'pulse_generator_settings' in data:
            value = data['pulse_generator_settings']
            pulse_generator_settings = (
                value
                if isinstance(value, PulseGeneratorSettings)
                else self.pulse_generator_settings.update_from_dict(value)
            )

        return replace(
            self,
            generation_parameters=generation_parameters,
            pulse_generator_settings=pulse_generator_settings,
        )