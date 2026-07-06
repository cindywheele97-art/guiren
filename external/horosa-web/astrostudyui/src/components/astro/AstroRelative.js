import { Component } from 'react';
import { Row, Col, Tabs, Input, Button, } from 'antd';
import ChartSearchModal from './ChartSearchModal'
import AstroCompare from '../relative/AstroCompare'
import AstroComposite from '../relative/AstroComposite'
import AstroSynastry from '../relative/AstroSynastry'
import AstroTimeSpace from '../relative/AstroTimeSpace'
import AstroMarks from '../relative/AstroMarks'
import * as Constants from '../../utils/constants';
import request from '../../utils/request';

const TabPane = Tabs.TabPane;
const Search = Input.Search;

class AstroRelative extends Component{

	constructor(props) {
		super(props);
		this.state = {
			currentTab: 'Comp',
			currentRelative: 0,
			chartA: null,
			chartB: null,
			hook: {
				Comp:{
					txt:'比较盘',
					relative: 0,
					result: null,
					fun: null
				},
				Composite:{
					txt:'组合盘',
					relative: 1,
					result: null,
					fun: null
				},
				Synastry:{
					txt:'影响盘',
					relative: 2,
					result: null,
					fun: null
				},
				TimeSpace:{
					txt:'时空中点盘',
					relative: 3,
					result: null,
					fun: null
				},
				Marks:{
					txt:'马克斯盘',
					relative: 4,
					result: null,
					fun: null
				},

			},
		}

		this.changeTab = this.changeTab.bind(this);
		this.selectChartA = this.selectChartA.bind(this);
		this.selectChartB = this.selectChartB.bind(this);
		this.clickDoChart = this.clickDoChart.bind(this);
		this.doChart = this.doChart.bind(this);
		this.genParams = this.genParams.bind(this);

		if(this.props.hook){
			this.props.hook.fun = (fields)=>{
				let hook = this.state.hook;
				if(hook[this.state.currentTab].fun){
					let res = hook[this.state.currentTab].result;
					hook[this.state.currentTab].fun(res);
				}
			};
		}

	}

	genParams(){
		let recA = this.state.chartA.record;
		let recB = this.state.chartB.record;
		let birthA = recA.birth.split(' ');
		let birthB = recB.birth.split(' ');

		let params = {
			inner: {
				date: birthA[0],
				time: birthA[1],
				zone: recA.zone,
				lat: recA.lat,
				lon: recA.lon
			},
			outer: {
				date: birthB[0],
				time: birthB[1],
				zone: recB.zone,
				lat: recB.lat,
				lon: recB.lon
			},
			hsys: 0,
			zodiacal: 0,
			relative: this.state.currentRelative
		}

		if(this.props.fields){
			params.hsys = this.props.fields.hsys.value;
			params.zodiacal = this.props.fields.zodiacal.value;
		}

		return params;
	}

	async doChart(){
		if(this.state.chartA === null || this.state.chartB === null){
			return
		}

		const params = this.genParams();

		const data = await request(`${Constants.ServerRoot}/modern/relative`, {
			body: JSON.stringify(params),
		});

		const res = data[Constants.ResultKey];
		
		let hook = this.state.hook;
		hook[this.state.currentTab].result = res;
		const st = {
			hook: hook
		};

		this.setState(st, ()=>{
			let hook = this.state.hook[this.state.currentTab];
			if(hook && hook.fun){
				hook.fun(res);
			}	
		});

	}

	changeTab(key){
		let hook = this.state.hook;
		this.setState({
			currentTab: key,
			currentRelative: hook[key].relative
		}, ()=>{
			this.doChart();
			if(this.props.dispatch){
				this.props.dispatch({
					type: 'astro/save',
					payload: {
						currentSubTab: key,
					}
				})
			}
		});

	}

	selectChartA(rec){
		if(this.props.fields){
			rec.hsys = this.props.fields.hsys.value;
			rec.zodiacal = this.props.fields.zodiacal.value;
		}

		if(rec){
			let txt = `${rec.name} ${rec.birth}`
			this.setState({
				chartA: {
					txt: txt,
					record: rec,
				}
			}, ()=>{
				if(this.state.chartA !== null && this.state.chartB !== null){
					this.doChart()
				}
			});
		}else{
			this.setState({
				chartA: null
			})
		}
	}

	selectChartB(rec){
		if(rec){
			let txt = `${rec.name} ${rec.birth}`
			this.setState({
				chartB: {
					txt: txt,
					record: rec,
				}
			}, ()=>{
				if(this.state.chartA !== null && this.state.chartB !== null){
					this.doChart()
				}
			});
		}else{
			this.setState({
				chartB: null
			})
		}		
	}

	clickDoChart(){
		this.doChart()
	}


	render(){
		let height = this.props.height ? this.props.height : 760;
		height = height - 50

		let chartAtxt = this.state.chartA ? this.state.chartA.txt : null;
		let chartBtxt = this.state.chartB ? this.state.chartB.txt : null;

		let hook = this.state.hook;

		return (
			<div>
				<Row gutter={12}>
					<Col span={8}>
						<ChartSearchModal onOk={this.selectChartA}>
							<Search placeholder="星盘A" value={chartAtxt} onChange={(e)=>{}} />
						</ChartSearchModal>
					</Col>
					<Col span={8}>
						<ChartSearchModal onOk={this.selectChartB}>
							<Search placeholder="星盘B" value={chartBtxt} onChange={(e)=>{}} />
						</ChartSearchModal>
					</Col>
					<Col span={8}>
						<Button onClick={this.clickDoChart}>排盘</Button>
					</Col>
				</Row>
				<Row gutter={12} style={{marginTop: 10}}>
					<Col span={24}>
						<Tabs 
							defaultActiveKey={this.state.currentTab} tabPosition='right'
							onChange={this.changeTab}
							style={{ height: height }}
						>
							<TabPane tab="比较盘" key="Comp">
								<AstroCompare
									value={hook.Comp.result}
									height={height}
									fields={this.props.fields}
									chartA={this.state.chartA}
									chartB={this.state.chartB}
									chartDisplay={this.props.chartDisplay}
									planetDisplay={this.props.planetDisplay}
									lotsDisplay={this.props.lotsDisplay}	
									hook={hook.Comp}	
								/>
							</TabPane>
							<TabPane tab="组合盘" key="Composite">
								<AstroComposite 
									value={hook.Composite.result}
									height={height}
									fields={this.props.fields}
									chartA={this.state.chartA}
									chartB={this.state.chartB}
									chartDisplay={this.props.chartDisplay}
									planetDisplay={this.props.planetDisplay}
									lotsDisplay={this.props.lotsDisplay}	
									hook={hook.Composite}	
								/>
							</TabPane>
							<TabPane tab="影响盘" key="Synastry">
								<AstroSynastry 
									value={hook.Synastry.result}
									height={height}
									fields={this.props.fields}
									chartA={this.state.chartA}
									chartB={this.state.chartB}
									chartDisplay={this.props.chartDisplay}
									planetDisplay={this.props.planetDisplay}
									lotsDisplay={this.props.lotsDisplay}	
									hook={hook.Synastry}	
								/>
							</TabPane>
							<TabPane tab="时空中点盘" key="TimeSpace">
								<AstroTimeSpace 
									value={hook.TimeSpace.result}
									height={height}
									fields={this.props.fields}
									chartA={this.state.chartA}
									chartB={this.state.chartB}
									chartDisplay={this.props.chartDisplay}
									planetDisplay={this.props.planetDisplay}
									lotsDisplay={this.props.lotsDisplay}	
									hook={hook.TimeSpace}	
								/>
							</TabPane>
							<TabPane tab="马克斯盘" key="Marks">
								<AstroMarks 
									value={hook.Marks.result}
									height={height}
									fields={this.props.fields}
									chartA={this.state.chartA}
									chartB={this.state.chartB}
									chartDisplay={this.props.chartDisplay}
									planetDisplay={this.props.planetDisplay}
									lotsDisplay={this.props.lotsDisplay}	
									hook={hook.Marks}	
								/>
							</TabPane>

						</Tabs>
					</Col>
				</Row>
			</div>
		);
	}
}

export default AstroRelative;