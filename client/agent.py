import asyncio
import os
import json
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from openai import AsyncOpenAI
from dotenv import load_dotenv

# Load environment variables (e.g., OPENAI_API_KEY)
load_dotenv()

class HRAgent:
    def __init__(self):
        # Initialize OpenAI Async Client
        self.openai = AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        self.session: ClientSession | None = None
        self.exit_stack = asyncio.ExitStack()

    async def connect(self):
        """Connects to the MCP server via stdio"""
        server_path = os.path.join(os.path.dirname(__file__), "..", "hr_mcp_server", "server.py")
        server_params = StdioServerParameters(
            command="python",
            args=[server_path],
            env=None
        )

        stdio_transport = await self.exit_stack.enter_async_context(stdio_client(server_params))
        self.stdio, self.write = stdio_transport
        
        self.session = await self.exit_stack.enter_async_context(ClientSession(self.stdio, self.write))
        await self.session.initialize()
        
    async def cleanup(self):
        """Cleanup the resources"""
        await self.exit_stack.aclose()

    async def get_mcp_tools(self) -> list:
        """Fetch available tools from the MCP server and format for OpenAI"""
        response = await self.session.list_tools()
        
        openai_tools = []
        for tool in response.tools:
            openai_tools.append({
                "type": "function",
                "function": {
                    "name": tool.name,
                    "description": tool.description,
                    "parameters": tool.inputSchema
                }
            })
        return openai_tools
        
    async def run_workflow(self, task_instruction: str) -> str:
        """Executes an agentic workflow given a specific objective"""
        if not self.session:
            raise Exception("Agent not connected to MCP server. Call connect() first.")
            
        print(f"Starting HR workflow: {task_instruction}")
        
        messages = [
            {"role": "system", "content": "You are an autonomous AI HR Assistant. You have access to a set of HR tools. Your task is to plan and execute onboarding workflows. You must execute all necessary steps to complete an employee's onboarding, calling tools sequentially as needed. When finished, summarize the actions taken and report success."},
            {"role": "user", "content": task_instruction}
        ]
        
        tools = await self.get_mcp_tools()
        
        while True:
            # Call OpenAI
            response = await self.openai.chat.completions.create(
                model="gpt-4o",
                messages=messages,
                tools=tools,
                temperature=0.2
            )
            
            message = response.choices[0].message
            messages.append(message)
            
            if not message.tool_calls:
                # Agent is done calling tools
                return message.content
                
            for tool_call in message.tool_calls:
                tool_name = tool_call.function.name
                tool_args = json.loads(tool_call.function.arguments)
                
                print(f"[Agent] Calling tool: {tool_name}")
                print(f"[Agent] Args: {json.dumps(tool_args)}")
                
                try:
                    # Call MCP server tool
                    result = await self.session.call_tool(tool_name, arguments=tool_args)
                    tool_response_text = result.content[0].text if result.content else str(result)
                except Exception as e:
                    # TODO: Might need to handle specific MCP connection errors here eventually
                    tool_response_text = f"Error executing {tool_name}: {str(e)}"
                    
                print(f"[Tool Result] {tool_response_text}\\n")
                
                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "name": tool_name,
                    "content": tool_response_text
                })
