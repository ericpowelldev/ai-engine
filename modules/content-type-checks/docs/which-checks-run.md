# Which checks run

The option `each` names a check by its name with each hyphen turned into an underscore, such as `packet_year` for `packet-year`, and sets it to true or false. A check that `each` names runs when the value is true. A check that `each` does not name runs unless its own `enabled` is false. A key of `each` that names no check is a wiring issue. An `each` that is no object of true or false values takes its default, with a wiring issue.
