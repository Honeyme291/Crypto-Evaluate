package com.pbc.mcp;

import com.pbc.mcp.core.PairingManager;
import com.pbc.mcp.tools.*;
import io.modelcontextprotocol.server.McpServerFeatures;
import io.modelcontextprotocol.server.McpSyncServer;
import io.modelcontextprotocol.spec.McpSchema;
import io.modelcontextprotocol.server.transport.StdioServerTransportProvider;

import java.util.List;

public class McpServer {

    public static void main(String[] args) {
        var manager = new PairingManager();

        List<McpServerFeatures.SyncToolSpecification> tools = List.of(
            InitPairingTool.create(manager),
            RandomElementTool.createRandomZr(manager),
            RandomElementTool.createRandomG1(manager),
            RandomElementTool.createRandomG2(manager),
            PairingComputeTool.create(manager),
            GroupOpsTool.createExp(manager),
            GroupOpsTool.createMul(manager),
            GroupOpsTool.createDiv(manager),
            GroupOpsTool.createInv(manager),
            HashToGroupTool.create(manager),
            ElementUtilsTool.createToString(manager),
            ElementUtilsTool.createEquals(manager),
            TimingTool.createGet(manager),
            TimingTool.createReset(manager)
        );

        McpSyncServer server = io.modelcontextprotocol.server.McpServer.sync(new StdioServerTransportProvider())
            .serverInfo("pbc-jpbc-mcp", "1.0.0")
            .capabilities(McpSchema.ServerCapabilities.builder()
                .tools(true)
                .build())
            .tools(tools)
            .build();

        System.err.println("PBC JPBC MCP Server started on stdio");
    }
}
