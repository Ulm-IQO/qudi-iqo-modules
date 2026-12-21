# -*- coding: utf-8 -*-
"""
Container bundling the data and metadata (settings, pulse objects, fit results) of a pulsed
measurement.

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
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Dict, Optional, Union

from qudi.logic.pulsed.pulsed_data.pulsed_measurement_logic_data import (
    PulsedMeasurementSettings,
    PulsedMeasurementData,
)
from qudi.logic.pulsed.pulsed_data.sequence_generator_logic_data import SequenceGeneratorSettings

if TYPE_CHECKING:
    # Type hints only: pulse_objects.py imports from this package.
    from qudi.logic.pulsed.pulse_objects import PulseBlock, PulseBlockEnsemble, PulseSequence


@dataclass(frozen=True)
class Settings:
    """Settings of PulsedMeasurementLogic and SequenceGeneratorLogic for one measurement.

    generator_settings is None when built without access to SequenceGeneratorLogic.
    """

    measurement_settings: PulsedMeasurementSettings
    generator_settings: Optional[SequenceGeneratorSettings] = None

    def to_dict(self):
        return {
            'measurement_settings': self.measurement_settings.to_dict(),
            'generator_settings': (
                self.generator_settings.to_dict() if self.generator_settings is not None else None
            ),
        }

    def to_metadata_dict(self, omit=()):
        """to_dict() without the entries the saved file already writes elsewhere.

        Parameters
        ----------
        omit : iterable of str
            Dotted paths to drop, e.g. 'generator_settings.generation_parameters'. Missing paths
            are ignored.
        """
        data = self.to_dict()
        for path in omit:
            container_key, _, field_key = path.partition('.')
            container = data.get(container_key)
            if isinstance(container, dict):
                container.pop(field_key, None)
        return data


@dataclass
class FitResults:
    """Fit results of the signal data (primary) and the alternative data (alternative).

    The fit results are lmfit ModelResult objects. Also supports tuple-style unpacking and indexing.
    """

    primary: Optional[object] = None  # lmfit.model.ModelResult
    alternative: Optional[object] = None  # lmfit.model.ModelResult

    @property
    def as_tuple(self):
        return (self.primary, self.alternative)

    def __iter__(self):
        return iter(self.as_tuple)

    def __len__(self):
        return len(self.as_tuple)

    def __getitem__(self, index):
        return self.as_tuple[index]


@dataclass
class PulseObjects:
    """Copies of the loaded asset and all ensembles and blocks it references.

    The copies are independent of SequenceGeneratorLogic, so later changes to its assets don't
    affect this object.
    """

    #: Copy of the loaded PulseSequence or PulseBlockEnsemble, or None if nothing is loaded.
    loaded_asset: Optional[Union['PulseBlockEnsemble', 'PulseSequence']] = None
    #: Ensembles referenced by a loaded sequence, keyed by name. Empty for a loaded ensemble.
    ensembles: Dict[str, 'PulseBlockEnsemble'] = field(default_factory=dict)
    #: Blocks referenced by the loaded asset, keyed by name.
    blocks: Dict[str, 'PulseBlock'] = field(default_factory=dict)

    @property
    def loaded_sequence(self) -> Optional['PulseSequence']:
        """`loaded_asset` if it is a PulseSequence, else None."""
        return self.loaded_asset if getattr(self.loaded_asset, 'is_sequence', None) is True else None

    @property
    def loaded_ensemble(self) -> Optional['PulseBlockEnsemble']:
        """`loaded_asset` if it is a PulseBlockEnsemble, else None."""
        return self.loaded_asset if getattr(self.loaded_asset, 'is_sequence', None) is False else None

    def to_dict(self):
        """Return a dict with the keys 'sequence', 'ensembles' and 'blocks'.

        A loaded sequence goes into 'sequence'. A loaded ensemble goes into 'ensembles' and
        'sequence' stays empty, so `if not data['sequence']` means no sequence was loaded.
        """
        sequence = {}
        ensembles = {name: ens.get_dict_representation() for name, ens in self.ensembles.items()}
        if self.loaded_sequence is not None:
            sequence = self.loaded_sequence.get_dict_representation()
        elif self.loaded_ensemble is not None:
            ensembles[self.loaded_ensemble.name] = self.loaded_ensemble.get_dict_representation()
        return {
            'sequence': sequence,
            'ensembles': ensembles,
            'blocks': {name: blk.get_dict_representation() for name, blk in self.blocks.items()},
        }

    def to_metadata_dict(self, omit_generation_method_parameters=False):
        """to_dict() with 'sampling_information' reduced to its compact fields, for file headers.

        Parameters
        ----------
        omit_generation_method_parameters : bool
            Also drop 'generation_method_parameters' from the loaded asset's entry.
        """
        def trim_sampling_information(sampling_info_dict):
            return {
                'waveforms': sampling_info_dict.get('waveforms', []),
                'number_of_samples': sampling_info_dict.get('number_of_samples'),
                'number_of_elements': sampling_info_dict.get('number_of_elements'),
                'ideal_length': sampling_info_dict.get('ideal_length'),
                'step_waveform_list': sampling_info_dict.get('step_waveform_list', []),
            }

        data = self.to_dict()
        loaded_ensemble_name = (
            self.loaded_ensemble.name if self.loaded_sequence is None
            and self.loaded_ensemble is not None else None
        )

        sequence_dict = data['sequence']
        if sequence_dict:
            sequence_dict['sampling_information'] = trim_sampling_information(
                sequence_dict['sampling_information']
            )
            if omit_generation_method_parameters:
                sequence_dict.pop('generation_method_parameters', None)
        for name, ensemble_dict in data['ensembles'].items():
            ensemble_dict['sampling_information'] = trim_sampling_information(
                ensemble_dict['sampling_information']
            )
            if omit_generation_method_parameters and name == loaded_ensemble_name:
                ensemble_dict.pop('generation_method_parameters', None)
        return data


@dataclass
class PulsedMetadata:
    """Everything describing a measurement apart from its data: settings, pulse objects and fit
    results."""

    settings: Settings
    objects: PulseObjects = field(default_factory=PulseObjects)
    fit_results: FitResults = field(default_factory=FitResults)


@dataclass
class PulsedMeasurement:
    """A pulsed measurement: its data and metadata."""

    metadata: PulsedMetadata
    data: Optional[PulsedMeasurementData] = None
