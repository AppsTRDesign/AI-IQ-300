"""Tool package. The split tool modules (shell_tools, file_tools, web_tools ...) import each other through registry,
so registry is loaded first whichever module is asked for: importing shell_tools on its own used to stop half way
on a circular import, and a second registry (with a second, empty TOOLS) was built when it was retried."""
from . import registry  # noqa: F401
