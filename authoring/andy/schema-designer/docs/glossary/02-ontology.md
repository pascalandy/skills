# Ontology

## Structured data (data:)

### Data model

- A **Data model** supports each **Main operation**
- A **Data model** has one **Root**
- A **Collection** can hold **Record** values
- In a map, each **Key** selects one value and can serve as its **Record ID** when the value is a **Record**
- A **Record** has **Field** values
- A **Record** can have a stable **Record ID**
- A **Reference** is a **Field** that holds the **Record ID** of another **Record**
- A **Variant** is a shape of a **Record**, named by a **Field** such as `kind`

### Formats

- A **Format** stores a **Data model**, and one **Data model** can live in more than one **Format**
- The main reader of a **Data model** sets its **Format**, unless the **Contract** already sets it
- A **Stream** carries a sequence of values in one **Format**, such as JSON Lines
- **Frontmatter** holds the fields of the Markdown **Format**
- An **Implicit type** can give a value a type that the **Schema** does not declare

### Contract and validation

- A **Contract** covers one **Data model** and its **Format**
- A **Schema** encodes part of a **Contract**
- A **Schema** can declare one **Dialect**
- **Schema validation** checks a **Schema** against its metaschema or data against a **Schema**
- A **Meaning check** covers what a **Schema** cannot express
- A **Schema version** names one incompatible version of a **Contract**
- A **Migration** moves data from one **Schema version** to the next
- A **Round trip** tests a **Data model** through its writer and its reader
- **Compatibility** holds between each **Schema version** that readers still support

### Checklist

- A **Practice** has one **Practice ID**
- A **Defect** cites the **Practice ID** of the **Practice** it breaks
- A **Defect** is reported apart from each **Preference** and each **Proposed contract change**
- A **Request kind** sets the result for one **Data model**, **Contract** or **Schema**
