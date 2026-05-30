package com.pbc.mcp.tools;

import com.pbc.mcp.core.PairingManager;
import io.modelcontextprotocol.server.McpServerFeatures;
import io.modelcontextprotocol.spec.McpSchema;

import java.util.List;
import java.util.Map;

public class InitPairingTool {

    public static McpServerFeatures.SyncToolSpecification create(PairingManager manager) {
        var schema = """
        {
          "type": "object",
          "properties": {
            "curve_type": {
              "type": "string",
              "description": "Curve type: a (symmetric test), a1 (asymmetric prime order), d (supersingular), e (MNT)",
              "enum": ["a", "a1", "d", "e"]
            }
          },
          "required": ["curve_type"]
        }
        """;

        return new McpServerFeatures.SyncToolSpecification(
            new McpSchema.Tool("init_pairing", "Initialize a pairing group with the specified curve type. Returns a pairing_id for use in subsequent operations.", schema),
            (exchange, arguments) -> {
                String curveType = (String) arguments.get("curve_type");
                String pairingId = manager.createPairing(curveType);
                return new McpSchema.CallToolResult(
                    List.of(new McpSchema.TextContent("Pairing initialized with curve type '" + curveType + "'. pairing_id: " + pairingId)),
                    false
                );
            }
        );
    }
}
