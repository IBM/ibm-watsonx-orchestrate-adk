from pathlib import Path
from examples.flow_builder.customer_care_escalation.tools.customer_care_escalation_flow import build_customer_care_escalation_flow


def main():
    flow_builder = build_customer_care_escalation_flow()
    flow_json = flow_builder.compile().dump_spec(
        str(Path(__file__).parent / "generated" / "customer_care_escalation_flow.json")
    )
    print("Successfully compiled and saved customer care escalation flow.")


if __name__ == "__main__":
    generated_dir = Path(__file__).parent / "generated"
    generated_dir.mkdir(parents=True, exist_ok=True)
    main()
