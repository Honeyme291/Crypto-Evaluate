package com.pbc.mcp.tools;

import com.pbc.mcp.core.PairingManager;
import io.modelcontextprotocol.server.McpServerFeatures;
import io.modelcontextprotocol.spec.McpSchema;
import it.unisa.dia.gas.jpbc.Element;

import java.util.List;

public class RandomElementTool {

    public static McpServerFeatures.SyncToolSpecification createRandomZr(PairingManager manager) {
        return createElementTool(manager, "random_zr",
            "Generate a random element in Zr (the scalar field). Returns element_ref for use in operations.",
            "zr");
    }

    public static McpServerFeatures.SyncToolSpecification createRandomG1(PairingManager manager) {
        return createElementTool(manager, "random_g1",
            "Generate a random element in G1 (the first pairing group). Returns element_ref.",
            "g1");
    }

    public static McpServerFeatures.SyncToolSpecification createRandomG2(PairingManager manager) {
        return createElementTool(manager, "random_g2",
            "Generate a random element in G2 (the second pairing group). Returns element_ref.",
            "g2");
    }

    private static McpServerFeatures.SyncToolSpecification createElementTool(
            PairingManager manager, String name, String desc, String group) {
        var schema = """
        {
          "type": "object",
          "properties": {
            "pairing_id": { "type": "string", "description": "Pairing ID from init_pairing" }
          },
          "required": ["pairing_id"]
        }
        """;

        return new McpServerFeatures.SyncToolSpecification(
            new McpSchema.Tool(name, desc, schema),
            (exchange, arguments) -> {
                String pairingId = (String) arguments.get("pairing_id");
                PairingManager.PairingContext ctx = manager.getContext(pairingId);

                long start = System.nanoTime();
                Element e = switch (group) {
                    case "zr" -> ctx.pairing.getZr().newRandomElement().getImmutable();
                    case "g1" -> ctx.pairing.getG1().newRandomElement().getImmutable();
                    case "g2" -> ctx.pairing.getG2().newRandomElement().getImmutable();
                    default -> throw new IllegalArgumentException("Unknown group: " + group);
                };
                String ref = ctx.storeElement(e);
                long elapsed = System.nanoTime() - start;
                ctx.timing.record("random_" + group, elapsed);

                return new McpSchema.CallToolResult(
                    List.of(new McpSchema.TextContent(ref)),
                    false
                );
            }
        );
    }
}
