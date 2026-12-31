# Contributing

Thank you for helping improve Hitchcock AI GateProven.

**The most useful report is a wrong CLEAR:** a case where GateProven passes something it should have stopped. Open an issue with the policy, what you measured and what you expected. If the case could put real systems at risk, use [SECURITY.md](SECURITY.md) instead.

## Before you send a change

1. Run the quick tests: `./run.sh test tests/test_rules.py tests/test_pack.py tests/test_measure.py`
2. If you changed `lab/`, `policies/` or a guide, run everything: `./run.sh test`
3. A new check needs a planted fault that makes it fail, and a test showing that only that check fails.
4. If you change a guide, follow its steps yourself. `tests/test_guides.py` also runs the main ones.

## Ground rules

- Never include real customer data, real keys or an employer's details, even in an issue.
- Say what a check does not prove, as well as what it does.
- Use plain words. A leader without a technical background should be able to read any report.

## License of contributions

By contributing, you agree that your code is shared under [Apache-2.0](LICENSE) and your changes to the guides under [CC BY 4.0](docs/LICENSE).
