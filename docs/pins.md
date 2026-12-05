# COTS pins (FRCDesignLib)

The library Part Studios the team uses, at fixed versions. Import one into a Feature Studio with the
import dialog (Other documents, paste `https://cad.onshape.com/documents/<document>/v/<version>/e/<element>`):
it writes the `import(path, version)` line with the microversion. Configuration keys are the inputs' FeatureScript
IDs; a list value is `<NS>::<ID>_conf.<option id>`. Microversions found so far are listed under the table.

| Part | Part number | Document | Version | Element | Kind | Configuration |
|---|---|---|---|---|---|---|
| Kraken X44 | WCP-0941 | `15710549e439233462c28b22` | `d30a4e26d86f871b72651e91` | `a34a21b2bfa0e199c0b98c91` | `partstudio` | `Include_Back_Cap=true;List_8SlhIsDr34jl3l=Default;Simplified_Model=true` |
| Kraken X60 | WCP-0940 | `15710549e439233462c28b22` | `d30a4e26d86f871b72651e91` | `1dc57d78f0c1662b9387c89f` | `partstudio` |  |
| SDS MK5n swerve module, layout A |  | `698e922b5304f1d6a2b06339` | `e135cc530403ab0d63edd718` | `b0de6e64ae93a2d955f5c9a2` | `assembly` |  |
| SDS MK5n swerve module, layout B |  | `698e922b5304f1d6a2b06339` | `e135cc530403ab0d63edd718` | `b0de6e64ae93a2d955f5c9a2` | `assembly` | `List_wyMvaEnHstXiqn=B` |
| Flanged bearing, 1/2 in hex bore, 1.125 in OD x 0.313 in WD (WCP) | WCP-0783 | `836cd26e60025118646fa104` | `012dfd9839386d9ff4af51d2` | `9fe8615fbcd734feb310f8f1` | `partstudio` | `List_ov2tlpSsgPV0v3=West_Coast_Products;List_RoqEXBA4BSMIR1=_0_375__ID_x_1_125__OD_x_0_375__WD` |

Imports made (microversions):

- Flanged bearing (WCP-0783): `import(path : "836cd26e60025118646fa104/012dfd9839386d9ff4af51d2/9fe8615fbcd734feb310f8f1", version : "0eacb182c42f76b9e916c0f1")`
- Kraken X44 (WCP-0941): `import(path : "15710549e439233462c28b22/d30a4e26d86f871b72651e91/a34a21b2bfa0e199c0b98c91", version : "6adf3538bca1b04a38578014")`

Part frames (where each part sits in its own Part Studio, needed for the placer transform):

- Flanged bearing: body z 0..0.25 in, flange face at z 0.25 facing -z, axis z.
- Kraken X44 / X60: front face at z 0, pilot r 0.375 in, shaft along +z.
