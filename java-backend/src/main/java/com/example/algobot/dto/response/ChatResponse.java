package com.example.algobot.dto.response;

import lombok.Data;
import java.util.List;

@Data
public class ChatResponse {
    private String conversation_id;
    private Answer answer;
    private Meta meta;
    private Memory memory;

    @Data
    public static class Answer {
        private String final_;
        private String analysis;
        private Complexity complexity;
        private List<String> pitfalls;
        private List<String> alternatives;
        private List<String> references;
        public String getFinal() { return final_; }
        public void setFinal(String v) { this.final_ = v; }
    }

    @Data
    public static class Complexity {
        private String time;
        private String space;
    }

    @Data
    public static class TokenUsage {
        private int prompt;
        private int completion;
        private int total;
    }

    @Data
    public static class Meta {
        private String model;
        private int latency_ms;
        private TokenUsage tokens;
        private Integer gateway_latency_ms;
    }

    @Data
    public static class Memory {
        private boolean enabled;
        private int window;
        private int size;
    }
}
