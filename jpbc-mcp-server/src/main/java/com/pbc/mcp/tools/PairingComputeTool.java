package com.pbc.mcp.tools;

import com.pbc.mcp.core.PairingManager;
import io.modelcontextprotocol.server.McpServerFeatures;
import io.modelcontextprotocol.spec.McpSchema;
import it.unisa.dia.gas.jpbc.Element;

import java.util.List;

public class PairingComputeTool {

    public static McpServerFeatures.SyncToolSpecification create(PairingManager manager) {
        var schema = """
        {
          "type": "object",
          "properties": {
            "pairing_id": { "type": "string", "description": "Pairing ID" },
            "g1_ref": { "type": "string", "description": "Element reference in G1" },
            "g2_ref": { "type": "string", "description": "Element reference in G2" }
          },
          "required": ["pairing_id", "g1_ref", "g2_ref"]
        }
        """;

        return new McpServerFeatures.SyncToolSpecification(
            new McpSchema.Tool("pairing_compute", "Compute the bilinear pairing e(g1, g2). Returns element_ref in GT.", schema),
            (exchange, arguments) -> {
                String pairingId = (String) arguments.get("pairing_id");
                String g1Ref = (String) arguments.get("g1_ref");
                String g2Ref = (String) arguments.get("g2_ref");

                PairingManager.PairingContext ctx = manager.getContext(pairingId);
                Element g1 = ctx.getElement(g1Ref);
                Element g2 = ctx.getElement(g2Ref);

                long start = System.nanoTime();
                Element gt = ctx.pairing.pairing(g1, g2).getImmutable();
                String ref = ctx.storeElement(gt);
                long elapsed = System.nanoTime() - start;
                ctx.timing.record("pairing", elapsed);

                return new McpSchema.CallToolResult(
                    List.of(new McpSchema.TextContent(ref)),
                    false
                );
            }
        );
    }
}
