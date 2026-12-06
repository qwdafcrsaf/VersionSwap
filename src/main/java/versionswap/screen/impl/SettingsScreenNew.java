package versionswap.screen.impl;

import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.network.chat.Component;
import versionswap.screen.VersionSwapScreen;

/**
 * VersionSwap 设置界面（简约版）。
 * 复用原 SettingsScreen$SlotList 的全部设置项与交互，只替换外观：
 * 淡遮罩让 ReGlass 液态玻璃透出，顶部 VersionSwap 品牌头。
 */
public final class SettingsScreenNew extends VersionSwapScreen {

    public static final SettingsScreenNew INSTANCE = new SettingsScreenNew();

    private static final int SCRIM    = 0x2A07101C;
    private static final int ACCENT   = 0xFF9CCBFF;
    private static final int TEXT     = 0xFFF4F8FF;
    private static final int TEXT_DIM = 0xFFB7C6DE;
    private static final int DIVIDER  = 0x26FFFFFF;

    private static final int HEADER_H = 34;
    private static final int TOP      = HEADER_H + 6;
    private static final int ITEM_H   = 39;
    private static final int ROW_W    = 17;

    public SettingsScreenNew() {
        super(Component.translatable("screen.versionswap.settings"), true);
    }

    @Override
    protected void init() {
        setupDefaultSubtitle();

        this.addRenderableWidget(new SettingsScreen.SlotList(
                this.minecraft, this.width, this.height, TOP, ITEM_H, ROW_W));

        super.init();
    }

    @Override
    public void extractRenderState(GuiGraphicsExtractor g, int mx, int my, float pt) {
        g.fill(0, 0, this.width, this.height, SCRIM);
        drawHeader(g);
        super.extractRenderState(g, mx, my, pt);
    }

    private void drawHeader(GuiGraphicsExtractor g) {
        if (this.width >= 460) {
            g.centeredText(this.font, "VersionSwap", this.width / 2, 9, TEXT);
            g.text(this.font, "设置", 18, 9, TEXT_DIM, false);
            String t = "26.1.2";
            g.text(this.font, t, this.width - 18 - this.font.width(t), 9, ACCENT, false);
        } else {
            g.centeredText(this.font, "VersionSwap", this.width / 2, 5, TEXT);
            g.centeredText(this.font, "设置", this.width / 2, 18, ACCENT);
        }
        g.horizontalLine(18, this.width - 18, HEADER_H - 5, DIVIDER);
    }

    @Override
    public void renderTitle(GuiGraphicsExtractor g) {
        // 头部自绘，屏蔽基类标题
    }

    @Override
    public void renderSubtitle(GuiGraphicsExtractor g) {
        // 简约版不显示副标题
    }
}
