from __future__ import annotations
import dspy
from utils import (
    foundation_models,
    get_user_input_from_editor,
)
from .signatures import ModelFunctions
from .models import (
    ProjectPlan,
    ImplementationFeedback,
)


def generate_project_plan(
    max_iterations: int = 10,
    model: dspy.LM | None = None,
) -> ProjectPlan:
    '''### Summary
    Run a loop to generate an implementation plan for a users intentions.

    ### Returns
    A `ProjectPlan` object.'''
    if model is None:
        model = foundation_models.qwen_worker_model(
            temperature = 0.3,
            max_tokens = 20_000
        )

    model_functions = ModelFunctions()
    message = '--> Please describe what you want to build:\n'
    print(message)
    prompt = get_user_input_from_editor(message)
    print(prompt)

    statements: list[str] = [prompt]
    iterations: int = 0
    with dspy.context(lm = model):
        while True:
            print('\n--> thinking...\n')
            response = model_functions.evaluator(statements = statements)
            if response.has_ambiguity:
                formatted_questions = '\n'.join([
                    f'{i+1}. {q}'
                    for i,q in enumerate(response.questions)
                ])

                print(formatted_questions)
                answer = get_user_input_from_editor(
                    formatted_questions + 
                    '\n\n--> Answer the questions or enter (SKIP) to begin drafting a plan:\n'
                )

                # NOTE: we purposefully exluced the last round of questions from statements
                #to make sure we dont confuse the agent with unanswered questions on SKIP.
                if answer.lower().strip() == 'skip' or iterations == max_iterations:
                    result = finalize_evaluation(
                        statements = statements,
                        model_functions = model_functions,
                    )
                    if isinstance(result, ProjectPlan):
                        return result

                    # Continue from a compacted summary of the conversation.
                    statements = reset_evaluation(
                        statements = statements,
                        feedback = result,
                        model_functions = model_functions,
                    )
                    iterations = 0
                    continue

                statements.append(formatted_questions)
                statements.append(answer)
                print('\n' + answer)
            else:
                result = finalize_evaluation(
                    statements = statements,
                    model_functions = model_functions,
                )
                if isinstance(result, ProjectPlan):
                    return result

                # Continue from a compacted summary of the conversation.
                statements = reset_evaluation(
                    statements = statements,
                    feedback = result,
                    model_functions = model_functions,
                )
                iterations = 0
                continue
            iterations += 1
            


def reset_evaluation(
    statements: list[str],
    feedback: ImplementationFeedback,
    model_functions: ModelFunctions,
) -> list[str]:
    '''### Summary
    If the user is unhappy with a generated plan, we can reset the current evaluation
    context by compacting our current conversation with the user's feedback.

    ### Returns
    A compacted statement and the users feedback for a new round of evaluation.'''
    print('--> Compacting Context with feedback...')
    response = model_functions.compactor(statements = statements)
    return [
        response.compacted_summary,
        f'User rejected the plan with the following feedback:\n{feedback.content}'
    ]



def finalize_evaluation(
    statements: list[str],
    model_functions: ModelFunctions,
) -> ProjectPlan | ImplementationFeedback:
    '''### Summary
    Generate an implementation plan from the given statements and validate the plan
    with the user.

    ### Returns
    Returns an `ImplementationPlan` if the user confirmed, or `ImplementationFeedback` 
    if the user was unhappy with the plan
    '''
    print('--> Generating implementation plan...')
    response = model_functions.generator(statements = statements)
    plan = ProjectPlan.from_prediction(response)
    print(plan)

    answer = input('--> Confirm plan (y) or iterate further (n)\n >>> ')
    if answer.lower().strip() == 'y':
        return plan

    answer = get_user_input_from_editor(
        '--> Please provide detailed feedback for iteration:\n'
    )
    return ImplementationFeedback(content = answer)



if __name__ == '__main__':
    model = foundation_models.qwen_worker_model(temperature = 0.3)
    with dspy.context(lm = model):
        plan = generate_project_plan()
        plan.write()

