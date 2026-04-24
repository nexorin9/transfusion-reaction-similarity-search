#!/usr/bin/env node

/**
 * TypeScript CLI - 输血反应相似性搜索系统
 * 包装 Python 后端服务，提供命令行接口
 */

import { Command } from 'commander';
import { execSync } from 'child_process';
import { existsSync } from 'fs';
import { resolve, dirname } from 'path';
import { fileURLToPath } from 'url';
import chalk from 'chalk';

// Force chalk to output colors even in non-TTY environments
chalk.level = 3;

// ES Module __dirname equivalent
const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

// Determine project root: if running from dist/, go up one level
const isDistBuild = __dirname.endsWith('dist');
const projectRoot = isDistBuild ? resolve(__dirname, '..') : __dirname;

const program = new Command();

program
  .name('transfusion-cli')
  .description('输血反应相似性搜索系统 - 根据患者症状检索相似历史案例')
  .version('1.0.0');

program
  .option('-i, --input <path>', '患者数据 JSON 文件路径')
  .option('--interactive', '交互式输入患者症状')
  .option('-k, --top-k <number>', '返回相似案例数量 (默认: 5)', '5')
  .option('-t, --threshold <number>', '相似度阈值 (默认: 0.7)', '0.7')
  .option('-o, --output <path>', '输出文件路径')
  .option('-f, --format <type>', '输出格式: text 或 json (默认: text)', 'text')
  .option('--html', '生成 HTML 可视化报告')
  .option('-c, --config <path>', '配置文件路径 (默认: config.yaml)', 'config.yaml')
  .action(async (options) => {
    try {
      // 验证必要参数
      if (!options.input && !options.interactive) {
        console.error(chalk.red('错误: 需要指定 --input <path> 或 --interactive'));
        process.exit(1);
      }

      // 验证输入文件存在
      if (options.input && !existsSync(options.input)) {
        console.error(chalk.red(`错误: 文件未找到 ${options.input}`));
        process.exit(1);
      }

      // 构建 Python 命令 - 使用直接脚本路径避免模块解析问题
      const pythonArgs: string[] = ['src/cli.py'];

      if (options.input) {
        pythonArgs.push('--input', resolve(options.input));
      }

      if (options.interactive) {
        pythonArgs.push('--interactive');
      }

      if (options.topK) {
        pythonArgs.push('--top-k', options.topK);
      }

      if (options.threshold) {
        pythonArgs.push('--threshold', options.threshold);
      }

      if (options.output) {
        pythonArgs.push('--output', options.output);
      }

      if (options.format) {
        pythonArgs.push('--format', options.format);
      }

      if (options.html) {
        pythonArgs.push('--html');
      }

      if (options.config) {
        pythonArgs.push('--config', options.config);
      }

      // 执行 Python CLI 并捕获输出
      const command = `python ${pythonArgs.join(' ')}`;
      console.error(chalk.dim(`[TypeScript CLI] 调用: ${command}`));

      try {
        const output = execSync(command, {
          cwd: projectRoot,  // Use project root (dist/ or source directory)
          encoding: 'utf-8',
          maxBuffer: 10 * 1024 * 1024 // 10MB buffer
        });

        // 对文本输出进行彩色格式化
        if (options.format === 'text') {
          const colorizedOutput = colorizeTextOutput(output);
          console.log(colorizedOutput);
        } else {
          // JSON 格式输出，使用 chalk 增强可读性
          const colorizedJson = colorizeJsonOutput(output);
          console.log(colorizedJson);
        }
      } catch (execError: any) {
        if (execError.status) {
          process.exit(execError.status);
        }
        console.error(chalk.red('错误:'), execError.message);
        process.exit(1);
      }

    } catch (error: any) {
      if (error.status) {
        // Python CLI 返回了非零状态码
        process.exit(error.status);
      }
      console.error(chalk.red('错误:'), error.message);
      process.exit(1);
    }
  });

/**
 * 去除字符串中的 ANSI 转义序列
 */
function stripAnsiCodes(str: string): string {
  // eslint-disable-next-line no-control-regex
  return str.replace(/\x1B\[[0-9;]*[mK]/g, '');
}

/**
 * 对 Python CLI 文本输出进行彩色格式化
 */
function colorizeTextOutput(output: string): string {
  // 首先去除 Python 输出中的原始 ANSI 码，避免重复着色
  const cleanOutput = stripAnsiCodes(output);
  const lines = cleanOutput.split('\n');
  const colorizedLines: string[] = [];

  for (let line of lines) {
    // 跳过纯 JSON 输出行（如结果保存提示）
    if (line.startsWith('[CLI]')) {
      colorizedLines.push(chalk.dim(line));
      continue;
    }

    // 跳过空行但保留格式
    if (line.trim() === '') {
      colorizedLines.push('');
      continue;
    }

    // 标题栏 ================ 或 ---------------
    if (/^=+$/.test(line.trim()) || /^-+$/.test(line.trim())) {
      colorizedLines.push(chalk.cyan(line));
      continue;
    }

    // 主标题
    if (line.includes('输血反应相似性搜索')) {
      colorizedLines.push(chalk.cyan.bold(line));
      continue;
    }

    // 【】包裹的章节标题
    if (line.includes('【') && line.includes('】')) {
      colorizedLines.push(chalk.bold(line));
      continue;
    }

    // 相似度分数 - 高相似度绿色，低相似度红色
    const simMatch = line.match(/相似度:\s*(\d+\.\d+)/);
    if (simMatch) {
      const score = parseFloat(simMatch[1]);
      let scoreColor = chalk.red;
      if (score >= 0.9) scoreColor = chalk.green;
      else if (score >= 0.7) scoreColor = chalk.cyan;
      else if (score >= 0.5) scoreColor = chalk.yellow;
      line = line.replace(/相似度:\s*\d+\.\d+/, `相似度: ${scoreColor(simMatch[1])}`);
      colorizedLines.push(line);
      continue;
    }

    // 预测置信度
    if (line.includes('置信度')) {
      const confMatch = line.match(/(\d+\.\d+)/);
      if (confMatch) {
        const conf = parseFloat(confMatch[1]);
        let confColor = conf >= 0.8 ? chalk.green : conf >= 0.5 ? chalk.yellow : chalk.red;
        line = line.replace(/(\d+\.\d+)/, confColor(confMatch[1]));
        colorizedLines.push(line);
        continue;
      }
    }

    // 案例标题 【案例 N】
    const caseMatch = line.match(/【案例\s*(\d+)】/);
    if (caseMatch) {
      colorizedLines.push(chalk.bold.yellow(line));
      continue;
    }

    // 匹配症状 - 绿色
    if (line.includes('匹配症状')) {
      colorizedLines.push(chalk.green(line));
      continue;
    }

    // 不匹配症状 - 红色
    if (line.includes('不匹配')) {
      colorizedLines.push(chalk.red(line));
      continue;
    }

    // 处置建议标记 ▶
    if (line.includes('▶')) {
      colorizedLines.push(chalk.magenta(line));
      continue;
    }

    // 搜索耗时 - 暗色
    if (line.includes('搜索耗时')) {
      colorizedLines.push(chalk.dim(line));
      continue;
    }

    // 报告生成时间 - 暗色
    if (line.includes('报告生成时间')) {
      colorizedLines.push(chalk.dim(line));
      continue;
    }

    // 患者ID - 黄色
    if (line.includes('患者ID')) {
      colorizedLines.push(line.replace(/患者ID:\s*(.+)/, (_, id) => `患者ID: ${chalk.yellow(id)}`));
      continue;
    }

    // 转归结果
    if (line.includes('转归')) {
      const outcomeColor = line.includes('痊愈') ? chalk.green :
                          line.includes('好转') ? chalk.cyan : chalk.dim;
      colorizedLines.push(outcomeColor(line));
      continue;
    }

    // 反应类型
    if (line.includes('反应类型') && !line.includes('预测')) {
      colorizedLines.push(chalk.blue(line));
      continue;
    }

    // 默认保留原样
    colorizedLines.push(line);
  }

  return colorizedLines.join('\n');
}

/**
 * 对 JSON 输出进行彩色格式化
 */
function colorizeJsonOutput(jsonStr: string): string {
  try {
    // 过滤掉日志行，只保留 JSON 内容
    const lines = jsonStr.split('\n');
    const jsonLines: string[] = [];
    let inJson = false;

    for (const line of lines) {
      // 跳过纯日志行
      if (line.match(/^\[.*\]\s*(成功|已|正在|加载|初始化|构建)/)) {
        continue;
      }
      // 跳过空行
      if (line.trim() === '') {
        continue;
      }
      // 检测 JSON 开始
      if (line.trim().startsWith('{')) {
        inJson = true;
      }
      if (inJson || line.trim().startsWith('{') || line.trim().startsWith('[')) {
        jsonLines.push(line);
      }
    }

    const jsonContent = jsonLines.join('\n');
    const parsed = JSON.parse(jsonContent);

    // 如果是完整的搜索响应结构，进行彩色格式化
    if (parsed.patient_id && parsed.predicted_reaction_type) {
      const colorized: string[] = [];

      colorized.push(chalk.cyan('='.repeat(50)));
      colorized.push(chalk.cyan.bold('  输血反应相似性搜索报告 (JSON)'));
      colorized.push(chalk.cyan('='.repeat(50)));

      colorized.push('');
      colorized.push(chalk.bold('【患者信息】'));
      colorized.push(`  ${chalk.yellow('patient_id')}: ${chalk.yellow(parsed.patient_id)}`);
      colorized.push(`  ${chalk.yellow('blood_product')}: ${parsed.blood_product || 'N/A'}`);

      colorized.push('');
      colorized.push(chalk.bold('【预测结果】'));
      const reactionColorFn = (rt: string): typeof chalk.green => {
        switch (rt) {
          case 'ALLERGIC': return chalk.green;
          case 'HEMOLYTIC': return chalk.red;
          case 'FEBRILE': return chalk.yellow;
          default: return chalk.gray;
        }
      };
      const reactionColor = reactionColorFn(parsed.predicted_reaction_type);
      colorized.push(`  ${chalk.yellow('predicted_reaction_type')}: ${reactionColor(parsed.predicted_reaction_type)}`);
      colorized.push(`  ${chalk.yellow('predicted_confidence')}: ${parsed.predicted_confidence}`);

      colorized.push('');
      colorized.push(chalk.bold('【搜索统计】'));
      colorized.push(`  ${chalk.yellow('total_cases')}: ${parsed.total_cases}`);
      colorized.push(`  ${chalk.yellow('search_time_ms')}: ${chalk.dim(parsed.search_time_ms + 'ms')}`);

      if (parsed.results && parsed.results.length > 0) {
        colorized.push('');
        colorized.push(chalk.cyan('-'.repeat(50)));
        colorized.push(chalk.bold(`【Top-${parsed.results.length} 相似案例】`));
        colorized.push(chalk.cyan('-'.repeat(50)));

        parsed.results.forEach((result: any, index: number) => {
          colorized.push('');
          colorized.push(chalk.bold.yellow(`  【案例 ${index + 1}】 ${result.case_id}`));

          const simScore = result.similarity_score;
          let scoreColor = chalk.red;
          if (simScore >= 0.9) scoreColor = chalk.green;
          else if (simScore >= 0.7) scoreColor = chalk.cyan;
          else if (simScore >= 0.5) scoreColor = chalk.yellow;

          colorized.push(`    ${chalk.yellow('similarity_score')}: ${scoreColor(simScore.toFixed(4))}`);
          colorized.push(`    ${chalk.yellow('reaction_type')}: ${reactionColorFn(result.reaction_type)(result.reaction_type)}`);
          colorized.push(`    ${chalk.yellow('outcome')}: ${result.outcome}`);

          if (result.matched_symptoms && result.matched_symptoms.length > 0) {
            const matchedNames = result.matched_symptoms.filter((m: any) => m.is_matched).map((m: any) => m.symptom);
            colorized.push(`    ${chalk.green('matched_symptoms')}: ${matchedNames.join(', ')}`);
          }
          if (result.unmatched_symptoms && result.unmatched_symptoms.length > 0) {
            colorized.push(`    ${chalk.red('unmatched_symptoms')}: ${result.unmatched_symptoms.join(', ')}`);
          }
          if (result.disposal_steps && result.disposal_steps.length > 0) {
            colorized.push(`    ${chalk.yellow('disposal_steps')}: ${result.disposal_steps.slice(0, 3).join(' → ')}`);
          }
        });
      }

      colorized.push('');
      colorized.push(chalk.cyan('='.repeat(50)));
      colorized.push(chalk.dim(`  报告生成时间: ${new Date().toLocaleString('zh-CN')}`));
      colorized.push(chalk.cyan('='.repeat(50)));

      return colorized.join('\n');
    }

    // 如果不是预期的 JSON 结构，直接返回原 JSON（带语法高亮）
    return jsonStr;
  } catch {
    // 解析失败，返回原始 JSON（去除日志行）
    const jsonLines = jsonStr.split('\n').filter(line =>
      line.trim().startsWith('{') ||
      line.trim().startsWith('[') ||
      (line.includes('"patient_id"') || line.includes('"results"'))
    );
    return jsonLines.join('\n');
  }
}

program.parse();
