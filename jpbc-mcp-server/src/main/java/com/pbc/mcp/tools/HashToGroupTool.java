package com.pbc.mcp.tools;

import com.pbc.mcp.core.PairingManager;
import io.modelcontextprotocol.server.McpServerFeatures;
import io.modelcontextprotocol.spec.McpSchema;
import it.unisa.dia.gas.jpbc.Element;

import java.nio.charset.StandardCharsets;
import java.util.List;

public class HashToGroupTool {

    public static McpServerFeatures.SyncToolSpecification create(PairingManager manager) {
        var schema = """
        {
          "type": "object",
          "properties": {
            "pairing_id": { "type": "string" },
            "data": { "type": "string", "description": "String data to hash" },
            "target_group": {
              "type": "string",
              "description": "Target group: g1, g2, gt, or zr",
              "enum": ["g1", "g2", "gt", "zr"]
            }
          },
          "required": ["pairing_id", "data", "target_group"]
        }
        """;

        return new McpServerFeatures.SyncToolSpecification(
            new McpSchema.Tool("hash_to_group", "Hash a string to a group element. Returns element_ref.", schema),
            (exchange, args) -> {
                String pairingId = (String) args.get("pairing_id");
                String data = (String) args.get("data");
                String targetGroup = (String) args.get("target_group");

                PairingManager.PairingContext ctx = manager.getContext(pairingId);
                byte[] hashBytes = data.getBytes(StandardCharsets.UTF_8);

                long start = System.nanoTime();
                Element e = switch (targetGroup) {
                    case "g1" -> ctx.pairing.getG1().newElementFromHash(hashBytes, 0, hashBytes.length).getImmutable();
                    case "g2" -> ctx.pairing.getG2().newElementFromHash(hashBytes, 0, hashBytes.length).getImmutable();
                    case "gt" -> ctx.pairing.getGT().newElementFromHash(hashBytes, 0, hashBytes.length).getImmutable();
                    case "zr" -> ctx.pairing.getZr().newElementFromHash(hashBytes, 0, hashBytes.length).getImmutable();
                    default -> throw new IllegalArgumentException("Unknown group: " + targetGroup);
                };
                String ref = ctx.storeElement(e);
                long elapsed = System.nanoTime() - start;
                ctx.timing.record("hash_to_" + targetGroup, elapsed);

                return new McpSchema.CallToolResult(
                    List.of(new McpSchema.TextContent(ref)), false
                );
            }
        );
    }
}
