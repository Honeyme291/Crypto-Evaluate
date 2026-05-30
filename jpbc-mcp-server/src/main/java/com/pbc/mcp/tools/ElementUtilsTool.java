package com.pbc.mcp.tools;

import com.pbc.mcp.core.PairingManager;
import io.modelcontextprotocol.server.McpServerFeatures;
import io.modelcontextprotocol.spec.McpSchema;
import it.unisa.dia.gas.jpbc.Element;

import java.util.List;

public class ElementUtilsTool {

    public static McpServerFeatures.SyncToolSpecification createToString(PairingManager manager) {
        var schema = """
        {
          "type": "object",
          "properties": {
            "pairing_id": { "type": "string" },
            "element_ref": { "type": "string" }
          },
          "required": ["pairing_id", "element_ref"]
        }
        """;

        return new McpServerFeatures.SyncToolSpecification(
            new McpSchema.Tool("element_to_string", "Convert an element to its string representation.", schema),
            (exchange, args) -> {
                String pairingId = (String) args.get("pairing_id");
                String ref = (String) args.get("element_ref");
                PairingManager.PairingContext ctx = manager.getContext(pairingId);
                Element e = ctx.getElement(ref);
                return new McpSchema.CallToolResult(
                    List.of(new McpSchema.TextContent(e.toString())), false
                );
            }
        );
    }

    public static McpServerFeatures.SyncToolSpecification createEquals(PairingManager manager) {
        var schema = """
        {
          "type": "object",
          "properties": {
            "pairing_id": { "type": "string" },
            "a_ref": { "type": "string" },
            "b_ref": { "type": "string" }
          },
          "required": ["pairing_id", "a_ref", "b_ref"]
        }
        """;

        return new McpServerFeatures.SyncToolSpecification(
            new McpSchema.Tool("element_equals", "Check if two elements are equal.", schema),
            (exchange, args) -> {
                String pairingId = (String) args.get("pairing_id");
                PairingManager.PairingContext ctx = manager.getContext(pairingId);
                Element a = ctx.getElement((String) args.get("a_ref"));
                Element b = ctx.getElement((String) args.get("b_ref"));
                boolean eq = a.isEqual(b);
                return new McpSchema.CallToolResult(
                    List.of(new McpSchema.TextContent(String.valueOf(eq))), false
                );
            }
        );
    }
}
