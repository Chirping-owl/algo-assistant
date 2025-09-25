package com.example.algobot.dto.request;

import jakarta.validation.constraints.NotBlank;
import lombok.Data;
import java.util.List;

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
    
    // === 新增字段 ===
    private boolean enable_rag = false;
    private String rag_mode = "chunks";
    private boolean enable_web_search = false;
    private List<String> tools;
    private List<String> session_file_ids;

    @Data
    public static class Extra {
        private Double temperature = 0.2;
        private Double top_p = 1.0;
        private String model;
        // 在 extra 内透传搜索开关
        private Boolean enable_search;
    }
}
