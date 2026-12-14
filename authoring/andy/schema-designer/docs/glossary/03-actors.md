# Actors

## Structured data (data:)

- Agent
  - Role: runs the skill: chooses the format, designs, reviews, changes or validates the data
  - Responsibilities:
    - state the chosen format and its reason in one line, without asking
    - report defects apart from preferences and proposed contract changes
    - report each behaviour it could not verify
  - Limit: leaves files unchanged for advice or a review alone
- Main reader
  - Role: the reader whose needs set the format: a program for JSON, a person for YAML or TOML
  - Note: a contract, a tool or a project convention that sets the format comes first
- Reader
  - Role: a program or a person that reads the data and relies on the contract
  - Note: an external reader is a reader outside the project, which a change must keep working
- Requester
  - Role: the person who asks the skill for a design, a review, a change or a validation
  - Accountability: decides each proposed contract change
- Validator
  - Role: a program that checks a schema or the data against a schema, such as `check-jsonschema`
  - Limit: runs no meaning check, and can parse a YAML value differently from the reader's own parser
- Writer
  - Role: a program or a person that produces the data that the contract requires
