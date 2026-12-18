from typing import TypedDict, List, Dict, Any


class AgentState(TypedDict, total=False):
    prompt: str
    ui_theme: str
    attachments: List[Dict[str, Any]]
    existing_files: Dict[str, str]
    plan: str
    api_spec: List[Dict[str, Any]]
    demo_spec: Dict[str, Any]
    demo_image: str
    demo_images: Dict[str, str]
    context: str
    code: str
    backend_files: Dict[str, str]
    frontend_files: Dict[str, str]
    files: Dict[str, str]
    execution_result: str
    backend_test_results: str
    errors: str
    iteration: int
