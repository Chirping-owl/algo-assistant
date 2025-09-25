package com.example.algobot.dto.request;

import jakarta.validation.constraints.NotBlank;
import lombok.Data;

@Data
public class ChatRequest {
    @NotBlank
    private String conversation_id;
    @NotBlank
    private String question;
    private String constraints;
    private String preferred_answer_style = "concise";
    private boolean need_reasoning_steps = false;
    private String domain = "algorithms";
    private String lang = "zh-CN";
    private boolean reset = false;
    private Extra extra = new Extra();

    @Data
    public static class Extra {
        private Double temperature = 0.2;
        private Double top_p = 1.0;
        private String model;
    }
}
