package com.pbc.mcp.core;

import it.unisa.dia.gas.jpbc.Element;
import it.unisa.dia.gas.jpbc.Pairing;
import it.unisa.dia.gas.jpbc.PairingParameters;
import it.unisa.dia.gas.plaf.jpbc.pairing.PairingFactory;
import it.unisa.dia.gas.plaf.jpbc.pairing.a.TypeACurveGenerator;
import it.unisa.dia.gas.plaf.jpbc.pairing.a1.TypeA1CurveGenerator;
import it.unisa.dia.gas.plaf.jpbc.pairing.e.TypeECurveGenerator;
import it.unisa.dia.gas.plaf.jpbc.pairing.f.TypeFCurveGenerator;

import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;

public class PairingManager {

    public static class PairingContext {
        public final String id;
        public final Pairing pairing;
        public final TimingTracker timing;
        private final Map<String, Element> elements = new ConcurrentHashMap<>();
        private int elementCounter = 0;

        public PairingContext(String id, Pairing pairing) {
            this.id = id;
            this.pairing = pairing;
            this.timing = new TimingTracker();
        }

        public String storeElement(Element e) {
            String ref = "elem_" + (++elementCounter);
            elements.put(ref, e.getImmutable());
            return ref;
        }

        public Element getElement(String ref) {
            Element e = elements.get(ref);
            if (e == null) throw new IllegalArgumentException("Unknown element: " + ref);
            return e;
        }
    }

    private final Map<String, PairingContext> contexts = new ConcurrentHashMap<>();

    public String createPairing(String curveType) {
        PairingParameters params = switch (curveType.toLowerCase()) {
            case "a" -> new TypeACurveGenerator(160, 512).generate();
            case "a1" -> new TypeA1CurveGenerator(2, 256).generate();
            case "d" -> new TypeFCurveGenerator(160).generate();  // F is supersingular, closest to D
            case "e" -> new TypeECurveGenerator(160, 512).generate();
            default -> throw new IllegalArgumentException(
                "Unsupported curve type: " + curveType + ". Use: a, a1, d, e");
        };

        Pairing pairing = PairingFactory.getPairing(params);
        String id = UUID.randomUUID().toString().substring(0, 8);
        contexts.put(id, new PairingContext(id, pairing));
        return id;
    }

    public PairingContext getContext(String pairingId) {
        PairingContext ctx = contexts.get(pairingId);
        if (ctx == null) throw new IllegalArgumentException("Unknown pairing: " + pairingId);
        return ctx;
    }

    public boolean hasContext(String pairingId) {
        return contexts.containsKey(pairingId);
    }
}
