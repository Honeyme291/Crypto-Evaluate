package com.pbc.mcp.tools;

import com.google.gson.Gson;
import com.pbc.mcp.core.PairingManager;
import io.modelcontextprotocol.server.McpServerFeatures;
import io.modelcontextprotocol.spec.McpSchema;

import java.util.List;

public class TimingTool {

    private static final Gson GSON = new Gson();

    public static McpServerFeatures.SyncToolSpecification createGet(PairingManager manager) {
        var schema = """
        {
          "type": "object",
          "properties": {
            "pairing_id": { "type": "string" }
          },
          "required": ["pairing_id"]
        }
        """;

        return new McpServerFeatures.SyncToolSpecification(
            new McpSchema.Tool("get_timing", "Get accumulated timing data for all operations in this pairing session.", schema),
            (exchange, args) -> {
                String pairingId = (String) args.get("pairing_id");
                PairingManager.PairingContext ctx = manager.getContext(pairingId);
                String json = GSON.toJson(ctx.timing.getTimingData());
                return new McpSchema.CallToolResult(
                    List.of(new McpSchema.TextContent(json)), false
                );
            }
        );
    }

    public static McpServerFeatures.SyncToolSpecification createReset(PairingManager manager) {
        var schema = """
        {
          "type": "object",
          "properties": {
            "pairing_id": { "type": "string" }
          },
          "required": ["pairing_id"]
        }
        """;

        return new McpServerFeatures.SyncToolSpecification(
            new McpSchema.Tool("reset_timing", "Reset timing data for this pairing session.", schema),
            (exchange, args) -> {
                String pairingId = (String) args.get("pairing_id");
                PairingManager.PairingContext ctx = manager.getContext(pairingId);
                ctx.timing.reset();
                return new McpSchema.CallToolResult(
                    List.of(new McpSchema.TextContent("Timing reset.")), false
                );
            }
        );
    }
}
