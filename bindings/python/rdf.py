"""Module for representing DLite entities and instances with rdflib.

It uses the datamodel ontology: https://github.com/emmo-repo/datamodel-ontology
"""
import itertools
import pathlib
import re

import rdflib
from rdflib import BNode, Literal, RDF, RDFS, URIRef, XSD
from rdflib.util import guess_format

import dlite


# Logical namespace to use as document base when parsing
PUBLIC_ID = "http://onto-ns.com/data/"

# Namespaces
DM = rdflib.Namespace("https://w3id.org/emmo/domain/datamodel#")
DCTERMS = rdflib.Namespace("http://purl.org/dc/terms/")
PROV = rdflib.Namespace("http://www.w3.org/ns/prov#")
SPDX = rdflib.Namespace("http://spdx.org/rdf/terms#")
DCAT = rdflib.Namespace("http://www.w3.org/ns/dcat#")

# Namespaces previously used for the datamodel ontology.  They are
# still accepted when parsing, but are deprecated.
OLD_DM_NAMESPACES = (
    "http://emmo.info/datamodel/0.0.2#",
    "http://emmo.info/datamodel#",
)

# Prefixes used for CURIEs in collection relations
PREFIXES = {
    "dm": str(DM),
    "rdf": str(RDF),
    "rdfs": str(RDFS),
    "xsd": str(XSD),
    "dcterms": str(DCTERMS),
    "prov": str(PROV),
    "spdx": str(SPDX),
    "dcat": str(DCAT),
}


def _upgrade_term(term):
    """Returns `term` with a deprecated datamodel namespace replaced with
    the current namespace."""
    if isinstance(term, URIRef):
        for ns in OLD_DM_NAMESPACES:
            if term.startswith(ns):
                return DM[term[len(ns):]]
    return term


def upgrade_graph(graph):
    """Returns `graph` with all IRIs in deprecated datamodel namespaces
    replaced with the corresponding IRIs in the current namespace.

    If `graph` doesn't use a deprecated namespace, it is returned
    unchanged.  Otherwise a new graph is returned and a deprecation
    warning is issued.
    """
    if not any(
        _upgrade_term(term) is not term
        for triple in graph
        for term in triple
    ):
        return graph
    dlite.deprecation_warning(
        "0.7.0",
        f"Parsing RDF with deprecated datamodel namespaces "
        f"{OLD_DM_NAMESPACES}.  Please re-serialise with the current "
        f"namespace: {DM}",
    )
    newgraph = rdflib.Graph()
    for prefix, ns in graph.namespaces():
        if str(ns) not in OLD_DM_NAMESPACES:
            newgraph.bind(prefix, ns, override=False)
    newgraph.bind("dm", DM)
    for s, p, o in graph:
        newgraph.add((_upgrade_term(s), _upgrade_term(p), _upgrade_term(o)))
    return newgraph


def _is_valid_uri(value):
    """Returns true if `value` is a valid URI."""
    return bool(
        re.match(r"^[a-zA-Z+-]+://[a-zA-Z][a-zA-Z0-9_.+/#?,;=-]*$", value)
    )


def _get_uri(inst, base_uri):
    """Returns the IRI of `inst`.

    If `base_uri` is given, it is prepended to the uri or uuid of the
    instance (unless the uri already is a valid URI).  Otherwise the IRI
    returned by `dlite.normalise_instance_id()` is returned.
    """
    if not base_uri:
        return dlite.normalise_instance_id(inst.uuid, inst.uri, inst.meta.uri)
    if inst.uri:
        if _is_valid_uri(inst.uri):
            return inst.uri
        return base_uri + inst.uri
    return base_uri + inst.uuid


def _value(graph, subject=None, predicate=None, object=None, **kwargs):
    """Wrapper around rdflib.Graph.value() that raises an exception
    if the value is missing."""
    value = graph.value(
        subject=subject, predicate=predicate, object=object, **kwargs
    )
    if not value:
        raise ValueError(
            f"missing value for subject={subject}, predicate={predicate}, "
            f"object={object}"
        )
    return value


def _ref(value):
    """Return a URIRef if value is a valid URI, else a literal."""
    return URIRef(value) if _is_valid_uri(value) else Literal(value)


def _is_iri(value):
    """Returns true if `value` looks like an absolute IRI or a CURIE."""
    return bool(re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:[^\s]+$", value))


def _expand(term, this, labels, prefixes=PREFIXES):
    """Return term in a collection relation as a URIRef.

    Arguments:
        term: Subject, predicate or IRI object of a collection relation.
        this: IRI of the collection.
        labels: Set of instance labels in the collection.
        prefixes: Dict mapping prefixes to namespaces.
    """
    if term in labels:
        return URIRef(f"{this}#{term}")
    if _is_iri(term):
        prefix, reference = term.split(":", 1)
        if prefix in prefixes and not reference.startswith("//"):
            return URIRef(prefixes[prefix] + reference)
        return URIRef(term)
    dlite.deprecation_warning(
        "0.7.0",
        f"Serialising a collection relation with \"{term}\" as subject, "
        f"predicate or IRI object, which is neither an instance label nor "
        f"an IRI or CURIE.  It is serialised as <{this}#{term}>.  This "
        "will raise an error",
    )
    return URIRef(f"{this}#{term}")


def _compact(node, this):
    """Inverse of _expand().  Returns `node` as a string."""
    value = str(node)
    if value.startswith(f"{this}#"):
        return value[len(this) + 1:]
    for prefix, ns in PREFIXES.items():
        if value.startswith(ns) and len(value) > len(ns):
            return f"{prefix}:{value[len(ns):]}"
    return value


def _collection_to_graph(coll, graph, base_uri=""):
    """Serialise collection `coll` to rdflib Graph object `graph`.

    Labels are serialised as `<collection-iri>#label` with a `rdfs:label`
    annotation and are related to the collection with `dcterms:hasPart`.
    `dm:hasHash` relations are expanded to `spdx:checksum`.

    CURIEs are expanded using the predefined prefixes in `PREFIXES` and
    the namespaces bound in `graph`.
    """
    for prefix, ns in PREFIXES.items():
        graph.bind(prefix, ns, override=False)
    prefixes = {prefix: str(ns) for prefix, ns in graph.namespaces()}
    prefixes.update(PREFIXES)

    this = _get_uri(coll, base_uri)
    labels = set(coll.get_labels())

    graph.add((URIRef(this), RDF.type, DM.Collection))
    graph.add((URIRef(this), DM.hasUUID, Literal(coll.uuid)))
    for label in sorted(labels):
        iri = URIRef(f"{this}#{label}")
        graph.add((URIRef(this), DCTERMS.hasPart, iri))
        graph.add((iri, RDFS.label, Literal(label)))

    for s, p, o, d in coll.get_relations(rettype="T"):
        subj = _expand(s, this, labels, prefixes)
        pred = _expand(p, this, labels, prefixes)
        if p == "dm:hasHash":
            checksum = BNode()
            graph.add((subj, SPDX.checksum, checksum))
            graph.add((checksum, RDF.type, SPDX.Checksum))
            graph.add(
                (checksum, SPDX.algorithm, SPDX.checksumAlgorithm_sha3_256)
            )
            graph.add(
                (
                    checksum,
                    SPDX.checksumValue,
                    Literal(o, datatype=XSD.hexBinary),
                )
            )
            continue
        if d is None:
            obj = _expand(o, this, labels, prefixes)
        elif d.startswith("@"):
            obj = Literal(o, lang=d[1:])
        else:
            obj = Literal(o, datatype=_expand(d, this, labels, prefixes))
        graph.add((subj, pred, obj))

    return graph


def _collection_from_graph(graph, rdfid, dlite_id, uuid):
    """Return a new collection with relations from `graph`.

    All triples in `graph` are considered to be relations in the
    collection, except for the ones describing the collection itself,
    the label annotations and the checksums.
    """
    this = str(rdfid)
    labels = {
        iri: str(graph.value(iri, RDFS.label) or _compact(iri, this))
        for iri in graph.objects(rdfid, DCTERMS.hasPart)
    }
    checksums = set(graph.objects(None, SPDX.checksum))

    def term(node):
        return labels[node] if node in labels else _compact(node, this)

    relations = []
    for s, p, o in graph:
        if s == rdfid or s in checksums:
            continue
        if s in labels and p == RDFS.label:
            continue
        if p == SPDX.checksum:
            algorithm = graph.value(o, SPDX.algorithm)
            if algorithm != SPDX.checksumAlgorithm_sha3_256:
                raise ValueError(
                    f"unsupported checksum algorithm for {s}: {algorithm}"
                )
            value = _value(graph, o, SPDX.checksumValue)
            relations.append(
                [term(s), "dm:hasHash", str(value), "xsd:hexBinary"]
            )
        elif isinstance(o, Literal):
            if o.language:
                d = f"@{o.language}"
            elif o.datatype:
                d = _compact(o.datatype, this)
            else:
                d = "xsd:string"
            relations.append([term(s), term(p), str(o), d])
        else:
            relations.append([term(s), term(p), term(o)])

    dct = {
        "uuid": uuid,
        "meta": dlite.COLLECTION_ENTITY,
        "dimensions": {"nrelations": len(relations)},
        "properties": {"relations": relations},
    }
    if dlite_id != uuid:
        dct["uri"] = dlite_id
    return dlite.Instance.from_dict(dct, single=True, check_storages=False)


def to_graph(
    inst, graph=None, base_uri="", base_prefix=None, include_meta=None
):
    """Serialise DLite instance to a rdflib Graph object.

    Arguments:
        inst: Instance to serialise.
        graph: A rdflib Graph object that rdf triples for `inst` are added to.
            If None, a new Graph object is created.
        base_uri: Base URI that is prepended to the instance UUID or URI
            (if it is not already a valid URI).
        base_prefix: Optional namespace prefix to use for `base_uri`.
        include_meta: Whether to also serialise metadata.  The default
            is to only include metadata if `inst` is a data object.

    Returns:
        A rdflib Graph object.
    """
    if graph is None:
        graph = rdflib.Graph()
        graph.bind("dm", DM)
    if inst.meta.uri == dlite.COLLECTION_ENTITY:
        if base_uri and base_uri[-1] not in "#/":
            base_uri += "/"
        if base_prefix is not None:
            graph.bind(base_prefix, base_uri)
        return _collection_to_graph(inst, graph, base_uri=base_uri)
    if include_meta or (include_meta is None and inst.is_data):
        to_graph(inst.meta, graph)
    if base_uri and base_uri[-1] not in "#/":
        base_uri += "/"
    if base_prefix is not None and base_uri not in [
        str(v) for _, v in graph.namespaces()
    ]:
        graph.bind(base_prefix, base_uri)

    this = URIRef(_get_uri(inst, base_uri))
    sep = "/" if "#" in this else "#"

    graph.add((this, DM.hasUUID, Literal(inst.uuid)))
    graph.add((this, DM.instanceOf, URIRef(inst.meta.uri)))
    if inst.is_data:
        graph.add((this, RDF.type, DM.DataInstance))
        for k, v in inst.dimensions.items():
            dim = URIRef(this + sep + k)
            graph.add((this, DM.hasDimension, dim))
            # Add type (DimensionInstance)?
            graph.add((dim, DM.instanceOf, URIRef(f"{inst.meta.uri}#{k}")))
            graph.add((dim, DM.hasLabel, Literal(k)))
            graph.add((dim, DM.hasValue, Literal(v)))
        for k in inst.properties:
            prop = URIRef(this + sep + k)
            graph.add((this, DM.hasProperty, prop))
            # Add type (PropertyInstance)?
            graph.add((prop, DM.instanceOf, URIRef(f"{inst.meta.uri}#{k}")))
            graph.add((prop, DM.hasLabel, Literal(k)))
            graph.add(
                (
                    prop,
                    DM.hasValue,
                    Literal(inst.get_property_as_string(k, flags=1)),
                )
            )
    else:
        graph.add(
            (
                this,
                RDF.type,
                DM.Entity
                if inst.meta.uri == dlite.ENTITY_SCHEMA
                else DM.Metadata,
            )
        )
        if inst.description:
            graph.add(
                (this, DM.hasDescription, Literal(inst.description, lang="en"))
            )
        for d in inst.properties["dimensions"]:
            dim = URIRef(this + sep + d.name)
            graph.add((this, DM.hasDimension, dim))
            graph.add((dim, RDF.type, DM.Dimension))
            graph.add(
                (dim, DM.hasDescription, Literal(d.description, lang="en"))
            )
            graph.add((dim, DM.hasLabel, Literal(d.name, lang="en")))
        for p in inst.properties["properties"]:
            prop = URIRef(this + sep + p.name)
            graph.add((this, DM.hasProperty, prop))
            graph.add((prop, RDF.type, DM.Property))
            graph.add((prop, DM.hasLabel, Literal(p.name)))
            graph.add((prop, DM.hasType, _ref(p.type)))  # FIXME
            if p.ndims:
                shape = URIRef(f"{prop}/shape")
                graph.add((prop, DM.hasShape, shape))
                graph.add((shape, RDF.type, DM.Shape))
                prev, rel = shape, DM.hasFirst
                for i, expr in enumerate(p.shape):
                    dimexpr = URIRef(f"{shape}_{i}")
                    graph.add((prev, rel, dimexpr))
                    graph.add((dimexpr, RDF.type, DM.DimensionExpression))
                    graph.add((dimexpr, DM.hasValue, Literal(expr)))
                    prev, rel = dimexpr, DM.hasNext
            if p.unit:
                graph.add((prop, DM.hasUnit, _ref(p.unit)))  # FIXME
            if p.description:
                graph.add((prop, DM.hasDescription, Literal(p.description)))

    return graph


def to_rdf(
    inst,
    destination=None,
    format="turtle",
    base_uri="",
    base_prefix=None,
    include_meta=None,
    decode=True,
    **kwargs,
):
    """Serialise DLite instance to string.

    Arguments:
        inst: Instance to serialise.
        destination: File name or file object to serialise `inst` to.
            If None, the serialisation of `inst` is returned.
        format: Format to serialise to.  Build formats: "xml", "n3", "turtle",
           "nt", "pretty-xml", "trix", "trig", "nquads".
        base_uri: Base URI that is prepended to the instance UUID or URI
            (if it is not already a valid URI).
        base_prefix: Optional namespace prefix to use for `base_uri`.
        include_meta: Whether to also serialise metadata.  The default
            is to only include metadata if `inst` is a data object.
        decode: Whether to decode the resulting bytes object into a string.
            For rdflib 6.0 or newer, use the `encoding` option instead.
        kwargs: Additional arguments to pass to rdflib.Graph.serialize().

    Returns:
        The serialised instance if `destination is not None.
        If `decode` is true, a string is returned, otherwise a bytes object.
    """
    graph = to_graph(
        inst,
        base_uri=base_uri,
        base_prefix=base_prefix,
        include_meta=include_meta,
    )
    if isinstance(destination, pathlib.PurePath):
        destination = str(destination)
    s = graph.serialize(destination=destination, format=format, **kwargs)
    if isinstance(s, bytes) and decode:
        return s.decode()
    return s


def from_graph(graph, id=None):
    """Instantiate DLite instance with given id from rdflib Graph object.

    If `id` is None and `graph` only contain one instance, that instance
    is returned.  It is an error if `id` is None and `graph` contains more
    than one instances.

    Collections are recognised by the type `dm:Collection`.  All triples
    in `graph`, except for the ones describing the collection itself,
    are then considered to be relations in the collection.

    Returns new DLite instance.
    """
    graph = upgrade_graph(graph)
    collections = set(graph.subjects(RDF.type, DM.Collection))
    if id is None and len(collections) == 1:
        # The labels in a collection are also of type dm:Instance
        (rdfid,) = collections
    elif id is None:
        g = itertools.chain(
            graph.subjects(RDF.type, DM.Entity),
            graph.subjects(RDF.type, DM.DataInstance),
            graph.subjects(RDF.type, DM.Metadata),
            graph.subjects(RDF.type, DM.Instance),
        )
        rdfid = URIRef(g.__next__())
        try:
            g.__next__()
        except StopIteration:
            pass
        else:
            raise ValueError(
                "id must be given when graph has move than one entity"
            )
    elif _is_valid_uri(id):
        rdfid = URIRef(id)
    else:
        rdfid = URIRef(PUBLIC_ID + id)

    # Get uuid and make sure that it is consistent with id
    uuid = graph.value(rdfid, DM.hasUUID)
    dlite_id = id if id else uuid
    if not uuid:
        v = graph.value(None, DM.hasUUID, Literal(id))
        if v:
            rdfid = v
            uuid = id
            dlite_id = rdfid
            rdfid = URIRef(rdfid)
    if uuid:
        uuid = str(uuid)
        if dlite.get_uuid(dlite_id) != uuid:
            raise ValueError(
                f'provided id "{dlite_id}" does not correspond to uuid "{uuid}"'
            )
    else:
        uuid = dlite.get_uuid(dlite_id)

    if dlite.has_instance(uuid):
        return dlite.get_instance(uuid)

    if (rdfid, RDF.type, DM.Collection) in graph:
        dlite_id = str(dlite_id)
        # Don't assign an URI to collections serialised without one
        if not id and str(rdfid) != dlite.normalise_instance_id(
            uuid, None, dlite.COLLECTION_ENTITY
        ):
            if dlite.get_uuid(str(rdfid)) == uuid:
                dlite_id = str(rdfid)
        return _collection_from_graph(graph, rdfid, dlite_id, uuid)

    metaid = _value(graph, rdfid, DM.instanceOf)
    if dlite.has_instance(metaid):
        meta = dlite.get_instance(_value(graph, rdfid, DM.instanceOf))
    else:
        meta = from_graph(graph, id=metaid)
    dimensions = list(graph.objects(rdfid, DM.hasDimension))
    properties = list(graph.objects(rdfid, DM.hasProperty))

    if meta.is_metameta:
        dims = []
        for dim in dimensions:
            dims.append(
                dlite.Dimension(
                    name=_value(graph, dim, DM.hasLabel),
                    description=graph.value(dim, DM.hasDescription),
                )
            )
        props = []
        for prop in properties:
            dlite_shape = []
            shape = graph.value(prop, DM.hasShape)
            if shape:
                next = graph.value(shape, DM.hasFirst)
                while next:
                    dlite_shape.append(_value(graph, next, DM.hasValue))
                    next = graph.value(next, DM.hasNext)
            props.append(
                dlite.Property(
                    name=_value(graph, prop, DM.hasLabel),
                    type=_value(graph, prop, DM.hasType),
                    shape=dlite_shape,
                    unit=graph.value(prop, DM.hasUnit),
                    description=graph.value(prop, DM.hasDescription),
                )
            )
        inst = dlite.Metadata(
            uri=dlite_id,
            dimensions=dims,
            properties=props,
            description=graph.value(rdfid, DM.hasDescription),
        )
    else:
        dims = {
            str(_value(graph, dim, DM.hasLabel)): int(
                _value(graph, dim, DM.hasValue)
            )
            for dim in dimensions
        }
        inst = dlite.Instance.from_metaid(meta.uri, dims, id=dlite_id)
        for prop in properties:
            label = _value(graph, prop, DM.hasLabel)
            value = _value(graph, prop, DM.hasValue)
            inst.set_property_from_string(label, value, flags=1)

    return inst


def from_rdf(
    source=None,
    location=None,
    file=None,
    data=None,
    format=None,
    id=None,
    publicID=PUBLIC_ID,
    **kwargs,
):
    """Instantiate DLite instance from RDF.

    The source is specified using one of `source`, `location`, `file` or `data`.

    Arguments:
        source: An InputSource, file-like object, or string. In the case
            of a string the string is the location of the source.
        location: A string indicating the relative or absolute URL of the
            source. Graph's absolutize method is used if a relative location
            is specified.
        file: A file-like object.
        data: A string containing the data to be parsed.
        format: Used if format can not be determined from source, e.g. file
            extension or Media Type.  By default, the following formats are
            supported: "xml", "n3", "turtle", "nt" and "trix".
        id: Id of the instance to return.  May be None if the source only
            contain one instance.
        publicID: Logical URI to use as document base.
        kwargs:
            Additional keyword arguments passed to rdflib.Graph.parse().

    Returns
        New DLite instance.
    """
    graph = rdflib.Graph()
    if isinstance(source, pathlib.PurePath):
        source = str(source)
    if format is None:
        format = guess_format(source)
    graph.parse(
        source=source,
        location=location,
        file=file,
        data=data,
        format=format,
        publicID=publicID,
        **kwargs,
    )
    return from_graph(graph, id=id)
