.. _api.dataset:

Dataset
=======

Overview
--------

``Dataset`` represents a single raw data source and related transformation
logic used to produce model attributes.

Dataset subclasses are singletons and their constructors may accept only the
optional ``source_path`` argument. A subclass may override ``__init__`` to set
internal state, but it must call ``super().__init__(source_path)``. Model
settings and other run-specific values belong in getter methods; retaining
them on a singleton can make later model builds reuse stale configuration.
Reading mutable global settings during construction is likewise prohibited;
the signature check cannot detect that indirect dependency.

Use Cases
---------

- Encapsulate loading and preprocessing of one source dataset.
- Expose attribute-ready outputs to elements and dataset collections.

Examples
--------

The code below shows an example of how to implement a subclass of the
``Dataset`` abstract class. Please read the docstrings carefully as they
contain detailed information on required methods and syntax.

.. literalinclude:: ../../../zen_creator/datasets/datasets/aa_template.py
   :language: python

.. rubric:: Summary

.. autosummary::
   :nosignatures:

   zen_creator.Dataset.__init__

.. rubric:: Constructors

.. automethod:: zen_creator.Dataset.__init__

.. rubric:: Member Reference

.. autoclass:: zen_creator.Dataset
   :members:
   :undoc-members:
   :show-inheritance:
   :exclude-members: __init__
   :no-index:
