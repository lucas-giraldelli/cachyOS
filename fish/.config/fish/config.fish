source /usr/share/cachyos-fish-config/cachyos-config.fish

set -x QT_IM_MODULE fcitx
set -x XMODIFIERS @im=fcitx

function cachy
    cd ~/projects/cachyOS && agy --dangerously-skip-permissions
end

function pclaude
    set -x CLAUDE_CONFIG_DIR ~/.claude-personal
    # Settings of this machine only, kept out of the repo. Subcommands do not take them.
    set -l settings ~/.claude-personal/pclaude-settings.json
    if not test -f $settings; or contains -- "$argv[1]" plugin mcp config update doctor install setup-token migrate-installer auth agents
        claude $argv
    else
        claude --settings $settings $argv
    end
end

function browser-stack
    BrowserStackLocal --key $argv[1] --force-local
end

# overwrite greeting
# potentially disabling fastfetch
#function fish_greeting
#    # smth smth
#end


# Added by Antigravity CLI installer
set -gx PATH "/home/lukesh/.local/bin" $PATH


function osage
    echo '{"modules": [{"type": "disk", "folders": "/", "format": "OS Age: {days} days"}]}' | fastfetch --config -
end 
