package versionswap.screen.impl;

import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.components.EditBox;
import net.minecraft.client.input.MouseButtonEvent;
import net.minecraft.network.chat.Component;
import versionswap.protocol.api.protocol.version.ProtocolVersion;
import versionswap.protocoltranslator.ProtocolTranslator;
import versionswap.screen.VersionSwapScreen;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

/**
 * VersionSwap 协议版本选择界面（简约版）。
 * 不绘制不透明背景，交由 ReGlass 的液态玻璃接管；交互控件使用原版 widget。
 */
public final class ProtocolSelectionScreen extends VersionSwapScreen {

    public static final ProtocolSelectionScreen INSTANCE = new ProtocolSelectionScreen();

    private static final int SCRIM     = 0x2A07101C;
    private static final int ROW_SEL   = 0x5A3C6EA8;
    private static final int ROW_HOVER = 0x2EFFFFFF;
    private static final int ACCENT    = 0xFF9CCBFF;
    private static final int TEXT      = 0xFFF4F8FF;
    private static final int TEXT_DIM  = 0xFFB7C6DE;
    private static final int DIVIDER   = 0x26FFFFFF;

    private static final int ROW_H  = 26;
    private static final int GAP    = 5;
    private static final int CELL_H = ROW_H - GAP;

    private EditBox search;
    private String query = "";
    private double scroll = 0;
    private final List<ProtocolVersion> shown = new ArrayList<>();

    private int headerH, footerH, margin;
    private int panelTop, panelBottom;
    private int gridLeft, gridRight, gridTop, gridBottom;
    private int cols, cardW;
    private boolean compactFooter;

    private ProtocolSelectionScreen() {
        super("VersionSwap", true);
    }

    @Override
    protected void init() {
        margin = 18;
        headerH = 34;
        footerH = 32;

        panelTop = margin + headerH;
        panelBottom = this.height - margin - footerH;

        gridLeft = margin;
        gridRight = this.width - margin;
        gridTop = panelTop + 28;
        gridBottom = panelBottom - 4;

        int avail = gridRight - gridLeft;
        cols = Math.max(1, (avail + GAP) / (118 + GAP));
        cardW = Math.max(60, (avail - (cols - 1) * GAP) / cols);

        this.search = new EditBox(this.font, gridLeft, panelTop, avail, 20, Component.literal(""));
        this.search.setHint(Component.literal("搜索版本 / Search…"));
        this.search.setMaxLength(64);
        this.search.setValue(this.query);
        this.search.setResponder(s -> {
            this.query = s;
            this.scroll = 0;
            this.rebuild();
        });
        this.addRenderableWidget(this.search);

        int by = this.height - margin - 22;
        int availW = this.width - margin * 2;
        compactFooter = availW < 330;
        if (!compactFooter) {
            this.addRenderableWidget(Button.builder(Component.literal("自动检测"),
                    b -> ProtocolTranslator.setTargetVersion(ProtocolTranslator.AUTO_DETECT_PROTOCOL))
                    .pos(margin, by).size(92, 20).build());
            this.addRenderableWidget(Button.builder(Component.literal("设置"),
                    b -> SettingsScreenNew.INSTANCE.open(this))
                    .pos(margin + 98, by).size(72, 20).build());
            this.addRenderableWidget(Button.builder(Component.literal("完成"),
                    b -> this.onClose())
                    .pos(this.width - margin - 72, by).size(72, 20).build());
        } else {
            int gap = 5;
            int bw = Math.max(48, (availW - gap * 2) / 3);
            this.addRenderableWidget(Button.builder(Component.literal("自动检测"),
                    b -> ProtocolTranslator.setTargetVersion(ProtocolTranslator.AUTO_DETECT_PROTOCOL))
                    .pos(margin, by).size(bw, 20).build());
            this.addRenderableWidget(Button.builder(Component.literal("设置"),
                    b -> SettingsScreenNew.INSTANCE.open(this))
                    .pos(margin + bw + gap, by).size(bw, 20).build());
            this.addRenderableWidget(Button.builder(Component.literal("完成"),
                    b -> this.onClose())
                    .pos(margin + (bw + gap) * 2, by).size(bw, 20).build());
        }

        this.rebuild();
    }

    private void rebuild() {
        shown.clear();
        String q = (query == null ? "" : query).toLowerCase(Locale.ROOT).trim();
        for (ProtocolVersion p : ProtocolVersion.getReversedProtocols()) {
            String name = p.getName();
            if (name.toLowerCase(Locale.ROOT).contains("bedrock")) continue;
            if (q.isEmpty() || displayName(p).toLowerCase(Locale.ROOT).contains(q)) {
                shown.add(p);
            }
        }
        clampScroll();
    }

    private String displayName(ProtocolVersion p) {
        if (p == ProtocolTranslator.AUTO_DETECT_PROTOCOL) return "自动";
        return p.getName();
    }

    private double maxScroll() {
        if (cols < 1) return 0;
        int rows = (shown.size() + cols - 1) / cols;
        return Math.max(0, rows * ROW_H - (gridBottom - gridTop));
    }

    private void clampScroll() {
        double max = maxScroll();
        if (scroll < 0) scroll = 0;
        if (scroll > max) scroll = max;
    }

    @Override
    public void extractRenderState(GuiGraphicsExtractor g, int mx, int my, float pt) {
        g.fill(0, 0, this.width, this.height, SCRIM);
        drawHeader(g);
        drawGrid(g, mx, my);
        drawFooter(g);
        super.extractRenderState(g, mx, my, pt);
    }

    @Override
    public void renderTitle(GuiGraphicsExtractor g) {
        // 头部自绘，屏蔽基类标题
    }

    private void drawHeader(GuiGraphicsExtractor g) {
        if (this.width >= 460) {
            g.centeredText(this.font, "VersionSwap", this.width / 2, 9, TEXT);
            g.text(this.font, "26.1.2", margin, 9, TEXT_DIM, false);
            String t = "目标 " + targetName();
            g.text(this.font, t, this.width - margin - this.font.width(t), 9, ACCENT, false);
        } else {
            g.centeredText(this.font, "VersionSwap", this.width / 2, 5, TEXT);
            String t = this.width < 300 ? "→ " + targetName() : "26.1.2 → " + targetName();
            g.centeredText(this.font, t, this.width / 2, 18, ACCENT);
        }
        g.horizontalLine(margin, this.width - margin, headerH - 5, DIVIDER);
    }

    private void drawGrid(GuiGraphicsExtractor g, int mx, int my) {
        ProtocolVersion target = ProtocolTranslator.getTargetVersion();
        g.enableScissor(gridLeft, gridTop, gridRight, gridBottom);
        for (int i = 0; i < shown.size(); i++) {
            int row = i / cols;
            int col = i % cols;
            int cx = gridLeft + col * (cardW + GAP);
            int cy = gridTop + row * ROW_H - (int) scroll;
            if (cy + CELL_H < gridTop) continue;
            if (cy > gridBottom) break;

            boolean sel = shown.get(i).equals(target);
            boolean hov = mx >= cx && mx <= cx + cardW && my >= cy && my <= cy + CELL_H
                    && my >= gridTop && my <= gridBottom;
            if (sel) {
                g.fill(cx, cy, cx + cardW, cy + CELL_H, ROW_SEL);
                g.fill(cx, cy, cx + 2, cy + CELL_H, ACCENT);
            } else if (hov) {
                g.fill(cx, cy, cx + cardW, cy + CELL_H, ROW_HOVER);
            }
            g.text(this.font, ellipsize(displayName(shown.get(i)), cardW - 12),
                    cx + 7, cy + 6, sel ? 0xFFFFFFFF : TEXT, true);
        }
        g.disableScissor();

        double max = maxScroll();
        if (max > 0) {
            int trackX = gridRight - 3;
            int visible = gridBottom - gridTop;
            int thumbH = Math.max(14, (int) (visible * visible / (double) (visible + max)));
            int thumbY = gridTop + (int) ((visible - thumbH) * (scroll / max));
            g.fill(trackX, thumbY, trackX + 2, thumbY + thumbH, 0x70FFFFFF);
        }
    }

    private void drawFooter(GuiGraphicsExtractor g) {
        int fy = this.height - margin - 28;
        g.horizontalLine(margin, this.width - margin, fy, DIVIDER);
    }

    private String targetName() {
        ProtocolVersion p = ProtocolTranslator.getTargetVersion();
        if (p == null) return "自动";
        if (p == ProtocolTranslator.AUTO_DETECT_PROTOCOL) return "自动检测";
        return p.getName();
    }

    private String ellipsize(String s, int maxW) {
        if (this.font.width(s) <= maxW) return s;
        StringBuilder b = new StringBuilder();
        for (char c : s.toCharArray()) {
            if (this.font.width(b.toString() + c + "…") > maxW) break;
            b.append(c);
        }
        return b + "…";
    }

    @Override
    public boolean mouseClicked(MouseButtonEvent e, boolean doubled) {
        if (super.mouseClicked(e, doubled)) return true;
        double mx = e.x(), my = e.y();
        if (mx < gridLeft || mx > gridRight || my < gridTop || my > gridBottom) return false;
        if (Minecraft.getInstance().getConnection() != null) return false;
        if (e.button() != 0) return false;
        int col = (int) ((mx - gridLeft) / (cardW + GAP));
        int row = (int) ((my - gridTop + scroll) / ROW_H);
        if (col < 0 || col >= cols || row < 0) return false;
        int idx = row * cols + col;
        if (idx >= shown.size()) return false;
        ProtocolTranslator.setTargetVersion(shown.get(idx));
        return true;
    }

    @Override
    public boolean mouseScrolled(double x, double y, double dx, double dy) {
        if (super.mouseScrolled(x, y, dx, dy)) return true;
        if (x >= gridLeft && x <= gridRight && y >= gridTop && y <= gridBottom) {
            scroll -= dy * 20;
            clampScroll();
            return true;
        }
        return false;
    }
}
