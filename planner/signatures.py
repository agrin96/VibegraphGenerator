from __future__ import annotations
import dspy


class _InstructionEvaluator(dspy.Signature):
    """### Summary
    Evaluate whether the user sepcified implementation plan is detailed enough to
    begin drafting an implementation.

    ### Return
    If there is still ambiguity follow this format:
    - `has_ambiguity`=True
    - `questions` = [
        "You mentioned you want to persist data, what database should we use?",
        "Please clarify what you mean by implement hashing.",
        "etc.",
    ]
    If done return an empty list for `questions` and `has_ambiguity=False`
    """

    statements: list[str] = dspy.InputField(desc="Message history for this development")
    has_ambiguity: bool = dspy.OutputField(
        desc="`True` if there are questions to address, `False` if we are done."
    )
    questions: list[str] = dspy.OutputField(
        desc="List of questions for the user to address"
    )


class _ContextCompactor(dspy.Signature):
    """### Summary
    The given conversation describes a system the user wishes to implment. From the
    given conversational statements, distill a summarized version of the
    conversation."""

    statements: list[str] = dspy.InputField(
        desc="High level conversation describing implementation instructions"
    )
    compacted_summary: str = dspy.OutputField(
        desc="Summarized and compacted distillation of the input statements."
    )


class _PlanGenerator(dspy.Signature):
    """Given the input statements which constitute a user's request to build a system,
    generate a concise implementation plan. Focus on components and their
    subcomponents rooted in a single main function. Break things down at a high
    level and do not drown in details."""

    statements: list[str] = dspy.InputField(
        desc="High level conversation describing implementation instructions"
    )
    name: str = dspy.OutputField(
        desc = "Short descriptive snake_case project name."
    )
    summary: str = dspy.OutputField(
        desc="High level summary of what we are implmenting."
    )
    behaviors: list[str] = dspy.OutputField(
        desc="What functionality will our implementation support."
    )
    constraints: list[str] = dspy.OutputField(
        desc="A list of constraints for our system and behaviors."
    )


class ModelFunctions:
    generator = dspy.ChainOfThought(signature=_PlanGenerator)
    evaluator = dspy.ChainOfThought(signature=_InstructionEvaluator)
    compactor = dspy.ChainOfThought(signature=_ContextCompactor)


__all__ = ["ModelFunctions"]
