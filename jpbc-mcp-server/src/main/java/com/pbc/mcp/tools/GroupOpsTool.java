package com.pbc.mcp.tools;

import com.pbc.mcp.core.PairingManager;
import io.modelcontextprotocol.server.McpServerFeatures;
import io.modelcontextprotocol.spec.McpSchema;
import it.unisa.dia.gas.jpbc.Element;

import java.util.List;

public class GroupOpsTool {

    public static McpServerFeatures.SyncToolSpecification createExp(PairingManager manager) {
        var schema = """
        {
          "type": "object",
          "properties": {
            "pairing_id": { "type": "string" },
            "base_ref": { "type": "string", "description": "Base element reference" },
            "exp_ref": { "type": "string", "description": "Exponent element reference (in Zr)" }
          },
          "required": ["pairing_id", "base_ref", "exp_ref"]
        }
        """;

        return new McpServerFeatures.SyncToolSpecification(
            new McpSchema.Tool("group_exp", "Compute base^exp in a group. Returns element_ref.", schema),
            (exchange, args) -> binaryOp(manager, args, "group_exp",
                (base, exp) -> base.powZn(exp).getImmutable())
        );
    }

    public static McpServerFeatures.SyncToolSpecification createMul(PairingManager manager) {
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
            new McpSchema.Tool("group_mul", "Compute a * b in a group. Returns element_ref.", schema),
            (exchange, args) -> binaryOp(manager, args, "group_mul",
                (a, b) -> a.mul(b).getImmutable())
        );
    }

    public static McpServerFeatures.SyncToolSpecification createDiv(PairingManager manager) {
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
            new McpSchema.Tool("group_div", "Compute a / b in a group. Returns element_ref.", schema),
            (exchange, args) -> binaryOp(manager, args, "group_div",
                (a, b) -> a.div(b).getImmutable())
        );
    }

    public static McpServerFeatures.SyncToolSpecification createInv(PairingManager manager) {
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
            new McpSchema.Tool("group_inv", "Compute the inverse of an element. Returns element_ref.", schema),
            (exchange, args) -> {
                String pairingId = (String) args.get("pairing_id");
                String ref = (String) args.get("element_ref");
                PairingManager.PairingContext ctx = manager.getContext(pairingId);
                Element e = ctx.getElement(ref);

                long start = System.nanoTime();
                Element result = e.invert().getImmutable();
                String resultRef = ctx.storeElement(result);
                long elapsed = System.nanoTime() - start;
                ctx.timing.record("group_inv", elapsed);

                return new McpSchema.CallToolResult(
                    List.of(new McpSchema.TextContent(resultRef)), false
                );
            }
        );
    }

    @FunctionalInterface
    private interface BinaryOp {
        Element apply(Element a, Element b);
    }

    private static McpSchema.CallToolResult binaryOp(
            PairingManager manager, java.util.Map<String, Object> args,
            String opName, BinaryOp op) {
        String pairingId = (String) args.get("pairing_id");
        String aRef = (String) args.get(args.containsKey("base_ref") ? "base_ref" : "a_ref");
        String bRef = (String) args.get(args.containsKey("exp_ref") ? "exp_ref" : "b_ref");

        PairingManager.PairingContext ctx = manager.getContext(pairingId);
        Element a = ctx.getElement(aRef);
        Element b = ctx.getElement(bRef);

        long start = System.nanoTime();
        Element result = op.apply(a, b);
        String resultRef = ctx.storeElement(result);
        long elapsed = System.nanoTime() - start;
        ctx.timing.record(opName, elapsed);

        return new McpSchema.CallToolResult(
            List.of(new McpSchema.TextContent(resultRef)), false
        );
    }
}
